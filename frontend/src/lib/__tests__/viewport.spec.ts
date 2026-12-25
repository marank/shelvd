import { afterEach, describe, expect, it, vi } from 'vitest'
import { followViewport, hideKeyboard, noFocusZoom } from '../viewport'

afterEach(() => vi.unstubAllGlobals())

describe('the visible part of a phone screen', () => {
  it('is given to CSS and follows the keyboard', () => {
    const view = Object.assign(new EventTarget(), { height: 700, offsetTop: 0 })
    vi.stubGlobal('visualViewport', view)
    followViewport()
    const root = document.documentElement.style
    expect(root.getPropertyValue('--vv-height')).toBe('700px')
    Object.assign(view, { height: 380, offsetTop: 40 })
    view.dispatchEvent(new Event('resize'))
    expect(root.getPropertyValue('--vv-height')).toBe('380px')
    expect(root.getPropertyValue('--vv-top')).toBe('40px')
  })

  it('limits the scale on iOS only, where pinching still zooms', () => {
    document.head.innerHTML = '<meta name="viewport" content="width=device-width">'
    const meta = document.querySelector('meta')!
    vi.stubGlobal('CSS', { supports: () => false })
    noFocusZoom()
    expect(meta.content).toBe('width=device-width')
    vi.stubGlobal('CSS', { supports: () => true })
    noFocusZoom()
    expect(meta.content).toBe('width=device-width, maximum-scale=1')
  })

  it('puts the keyboard away on a touch device, never the cursor on a desktop', () => {
    const field = document.body.appendChild(document.createElement('input'))
    const touch = (matches: boolean) => vi.stubGlobal('matchMedia', () => ({ matches }))
    field.focus()
    touch(false)
    hideKeyboard()
    expect(document.activeElement).toBe(field)
    touch(true)
    hideKeyboard()
    expect(document.activeElement).not.toBe(field)
  })
})
