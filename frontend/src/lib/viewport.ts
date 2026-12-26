/**
 * What is really visible on a phone. An on-screen keyboard doesn't make iOS's layout
 * viewport smaller: a full-screen panel keeps its height and the page is pushed up behind
 * the keyboard instead. So the visible part is measured and given to CSS as `--vv-height`
 * and `--vv-top`; a full-screen panel takes those and ends above the keyboard. Its background
 * goes on below it: iOS draws translucent buttons over the keyboard, and the page behind
 * would show through them.
 */
export function followViewport(): void {
  const view = window.visualViewport
  if (!view) return
  const root = document.documentElement
  const apply = () => {
    root.style.setProperty('--vv-height', `${view.height}px`)
    root.style.setProperty('--vv-top', `${view.offsetTop}px`)
  }
  view.addEventListener('resize', apply)
  view.addEventListener('scroll', apply)
  apply()
}

/**
 * iOS zooms into a field whose text is smaller than 16px and stays zoomed. It doesn't when
 * the page allows no scale above 1 – and still lets people pinch to zoom, since Safari
 * ignores the limit for gestures. Other browsers would lose pinching, so only iOS gets it.
 */
const isIos = () => CSS.supports('-webkit-touch-callout', 'none')

export function noFocusZoom(): void {
  const meta = document.querySelector<HTMLMetaElement>('meta[name="viewport"]')
  if (meta && isIos()) meta.content += ', maximum-scale=1'
}

/** A device without a hardware keyboard at hand: fields aren't focused by themselves there. */
export const touchOnly = (): boolean => window.matchMedia('(hover: none)').matches

/** A phone: touch only and narrow. */
export const onPhone = (): boolean => touchOnly() && window.matchMedia('(max-width: 767px)').matches

/**
 * Focus a field without the page moving. iOS pushes the whole page up to bring the field
 * above the keyboard, even one that is visible there anyway; it doesn't for a field it takes
 * to be at the very top.
 */
export function focusStill(field: HTMLElement): void {
  if (isIos()) {
    field.style.transform = 'translateY(-2000px)'
    // Its own panel scrolls instead, once the keyboard is there.
    const show = () =>
      field === document.activeElement && field.scrollIntoView({ block: 'nearest' })
    window.visualViewport?.addEventListener('resize', show, { once: true })
    requestAnimationFrame(() => {
      field.style.transform = ''
      show()
    })
  }
  field.focus({ preventScroll: true })
}

/** For `touchend` in a full-screen panel: a tap on a text field focuses it like that. */
export function tapStill(event: TouchEvent): void {
  const field = (event.target as Element).closest<HTMLElement>(
    'textarea, input:not([type=date], [type=checkbox], [type=radio], [type=file])',
  )
  // Not cancelable: the finger was scrolling. Focused already: the tap sets the caret.
  if (!field || !isIos() || !event.cancelable || field === document.activeElement) return
  event.preventDefault()
  focusStill(field)
}

/** Put the on-screen keyboard away once what was typed is sent. */
export function hideKeyboard(): void {
  if (touchOnly() && document.activeElement instanceof HTMLElement) document.activeElement.blur()
}
