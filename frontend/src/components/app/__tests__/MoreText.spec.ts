import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderComponent, settle } from '@/test/utils'
import MoreText from '../MoreText.vue'

/** jsdom lays nothing out: says how high the text is and how much of it shows. */
function measure(whole: number, shown: number) {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      constructor(private seen: (entries: { target: object }[]) => void) {}
      observe = () => this.seen([{ target: { scrollHeight: whole, clientHeight: shown } }])
      unobserve() {}
      disconnect() {}
    },
  )
}
const button = () => document.querySelector<HTMLElement>('[data-testid="summary-more"]')

describe('a description', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('unfolds and folds again where more of it is cut off', async () => {
    measure(200, 90)
    await renderComponent(MoreText, { props: { text: 'A long text' } })
    await settle()
    expect(button()!.getAttribute('aria-expanded')).toBe('false')
    expect(document.querySelector('.line-clamp-4')).not.toBeNull()
    button()!.click()
    await settle()
    expect(button()!.getAttribute('aria-expanded')).toBe('true')
    expect(document.querySelector('.line-clamp-4')).toBeNull()
    button()!.click()
    await settle()
    expect(document.querySelector('.line-clamp-4')).not.toBeNull()
  })

  it('has no button when all of it shows', async () => {
    measure(60, 60)
    await renderComponent(MoreText, { props: { text: 'Short' } })
    await settle()
    expect(button()).toBeNull()
  })
})
