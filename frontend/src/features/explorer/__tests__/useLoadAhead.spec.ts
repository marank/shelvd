import { beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope, nextTick, ref } from 'vue'
import { useLoadAhead } from '../composables/useLoadAhead'

/** The observers alive, each able to say that the end is (or isn't) near. */
let watching: { near: (isIntersecting: boolean) => void; options: IntersectionObserverInit }[]

beforeEach(() => {
  watching = []
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      private entry
      constructor(callback: (entries: { isIntersecting: boolean }[]) => void, options = {}) {
        this.entry = {
          near: (isIntersecting: boolean) => callback([{ isIntersecting }]),
          options,
        }
      }
      observe() {
        watching.push(this.entry)
      }
      disconnect() {
        watching = watching.filter((entry) => entry !== this.entry)
      }
    },
  )
})

describe('useLoadAhead', () => {
  it('asks for the next page while the end is still out of sight, and looks again after it', async () => {
    const scroller = document.createElement('div')
    const ready = ref(true)
    const loaded = ref(60)
    const load = vi.fn<() => void>(() => {
      ready.value = false
    })
    const scope = effectScope()
    scope.run(() =>
      useLoadAhead({ scroller, end: document.createElement('div'), ready, loaded, load }),
    )

    expect(watching).toHaveLength(1)
    // Measured in the list itself: a margin around the window has no effect inside it.
    expect(watching[0]?.options).toEqual({ root: scroller, rootMargin: '0px 0px 200% 0px' })
    watching[0]?.near(false)
    expect(load).not.toHaveBeenCalled()
    watching[0]?.near(true)
    expect(load).toHaveBeenCalledTimes(1)

    // Nothing more is asked for while a page is on its way.
    await nextTick()
    expect(watching).toHaveLength(0)

    // The end is still near once it's there: the next one follows without scrolling.
    loaded.value = 120
    ready.value = true
    await nextTick()
    expect(watching).toHaveLength(1)
    watching[0]?.near(true)
    expect(load).toHaveBeenCalledTimes(2)

    scope.stop()
    expect(watching).toHaveLength(0)
  })
})
