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
export function noFocusZoom(): void {
  const meta = document.querySelector<HTMLMetaElement>('meta[name="viewport"]')
  if (meta && CSS.supports('-webkit-touch-callout', 'none')) meta.content += ', maximum-scale=1'
}

/** A device without a hardware keyboard at hand: fields aren't focused by themselves there. */
export const touchOnly = (): boolean => window.matchMedia('(hover: none)').matches

/** A phone: touch only and narrow. */
export const onPhone = (): boolean => touchOnly() && window.matchMedia('(max-width: 767px)').matches

/** Put the on-screen keyboard away once what was typed is sent. */
export function hideKeyboard(): void {
  if (touchOnly() && document.activeElement instanceof HTMLElement) document.activeElement.blur()
}
