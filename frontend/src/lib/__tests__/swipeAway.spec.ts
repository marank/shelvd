import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { swipeAway } from '../swipeAway'

describe('pushing a panel away', () => {
  const close = vi.fn<() => void>()
  let panel: HTMLElement
  let shade: HTMLElement

  /** A finger going through the points, `ms` between them. */
  function swipe(points: [number, number][], ms = 100, end = 'touchend') {
    const send = (type: string, at: [number, number] | null, time: number) => {
      const event = new Event(type, { bubbles: true })
      const touches = at ? [{ clientX: at[0], clientY: at[1] }] : []
      Object.defineProperties(event, { touches: { value: touches }, timeStamp: { value: time } })
      panel.dispatchEvent(event)
    }
    points.forEach((at, i) => send(i ? 'touchmove' : 'touchstart', at, i * ms))
    if (end) send(end, null, points.length * ms)
  }

  beforeEach(() => {
    close.mockClear()
    document.body.innerHTML = '<div data-slot="sheet-overlay"></div><div></div>'
    shade = document.body.children[0] as HTMLElement
    panel = document.body.children[1] as HTMLElement
    Object.defineProperty(panel, 'offsetWidth', { value: 300 })
    for (const [name, listener] of Object.entries(swipeAway(close)))
      panel.addEventListener(name, listener as EventListener)
  })
  afterEach(() => (document.body.innerHTML = ''))

  it('follows the finger and closes past a third', () => {
    swipe([[250, 100], [200, 100], [130, 104]], 1000, '') // prettier-ignore
    expect(panel.style.transform).toBe('translateX(-120px)')
    expect(shade.style.opacity).toBe('0.6')
    swipe([[250, 100], [200, 100], [130, 104]], 1000) // prettier-ignore
    expect(close).toHaveBeenCalledOnce()
  })

  it('closes with a short flick', () => {
    swipe([[250, 100], [235, 100], [210, 100]], 16) // prettier-ignore
    expect(close).toHaveBeenCalledOnce()
  })

  it('slides back when let go early or interrupted', () => {
    swipe([[250, 100], [200, 100]], 1000) // prettier-ignore
    swipe([[250, 100], [50, 100]], 1000, 'touchcancel') // prettier-ignore
    expect(close).not.toHaveBeenCalled()
    expect(panel.style.transform).toBe('')
    expect(shade.style.opacity).toBe('')
  })

  it('leaves scrolling and taps alone', () => {
    swipe([[250, 100], [245, 160], [100, 170]], 16) // prettier-ignore
    swipe([[250, 100], [247, 101]], 16) // prettier-ignore
    expect(close).not.toHaveBeenCalled()
    expect(panel.style.transform).toBe('')
  })

  it('pushes a drawer down by its head', () => {
    document.body.innerHTML =
      '<div data-slot="sheet-overlay"></div><div data-slot="sheet-content"><header></header></div>'
    const drawer = document.body.children[1] as HTMLElement
    Object.defineProperty(drawer, 'offsetHeight', { value: 400 })
    panel = drawer.children[0] as HTMLElement
    for (const [name, listener] of Object.entries(swipeAway(close, 'down')))
      panel.addEventListener(name, listener as EventListener)
    swipe([[100, 300], [100, 200]], 1000) // prettier-ignore
    swipe([[100, 300], [102, 400]], 1000) // prettier-ignore
    expect(close).not.toHaveBeenCalled()
    swipe([[100, 300], [102, 400], [102, 500]], 1000, '') // prettier-ignore
    expect(drawer.style.transform).toBe('translateY(200px)')
    swipe([[100, 300], [102, 400], [102, 500]], 1000) // prettier-ignore
    expect(close).toHaveBeenCalledOnce()
  })
})
