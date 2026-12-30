import { afterEach, describe, expect, it, vi } from 'vitest'
import { effectScope, nextTick, ref } from 'vue'
import { useKeepPlace } from '../composables/useKeepPlace'

/** A list 500 px high whose cards sit where `tops` says, less what has been scrolled. */
function list(tops: Record<string, number>) {
  const scroller = document.createElement('div')
  const box = (top: number, height: number) => ({ top, bottom: top + height }) as DOMRect
  scroller.getBoundingClientRect = () => box(0, 500)
  for (const id of Object.keys(tops)) {
    const card = document.createElement('button')
    card.dataset.itemId = id
    card.getBoundingClientRect = () => box(tops[id]! - scroller.scrollTop, 100)
    scroller.append(card)
  }
  return scroller
}

const scope = effectScope()
afterEach(() => scope.stop())

describe('the list while the detail column opens and closes', () => {
  it('keeps the tapped card where it is, else the first one in sight', async () => {
    const tops = { a: 0, b: 1100, c: 1200 }
    const scroller = list(tops)
    scroller.scrollTop = 1000
    const selected = ref<string>()
    const width = ref(900)
    scope.run(() => useKeepPlace({ scroller, selected, width }))

    selected.value = 'c'
    await nextTick()
    expect(scroller.style.overflowAnchor).toBe('none')
    Object.assign(tops, { b: 1900, c: 2100 })
    width.value = 500
    await nextTick()
    expect(scroller.scrollTop).toBe(1900)
    await vi.waitFor(() => expect(scroller.style.overflowAnchor).toBe(''))

    // Another copy in the open column, a window made smaller: nothing of ours.
    selected.value = 'a'
    await nextTick()
    width.value = 450
    await nextTick()
    expect(scroller.scrollTop).toBe(1900)

    // Closed with the selected one out of sight: the first in sight stays.
    selected.value = undefined
    await nextTick()
    Object.assign(tops, { b: 1100, c: 1200 })
    width.value = 900
    await nextTick()
    expect(scroller.scrollTop).toBe(1100)
  })
})
