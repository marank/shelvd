/**
 * Lets a finger push a panel off the left edge: listeners for the panel (`v-on`), whose
 * `touch-action` is `pan-y` so that lists in it still scroll. Let go past a third, or with a
 * flick, it closes from where it is; otherwise it slides back.
 */
export function swipeAway(close: () => void) {
  let from: { x: number; y: number } | null = null
  let last = { x: 0, time: 0, speed: 0 }
  let way = 0
  let held = false

  const panelOf = (event: TouchEvent) => event.currentTarget as HTMLElement
  /** The panel and its backdrop, which clears as the panel leaves. */
  function show(panel: HTMLElement, transition: string) {
    panel.style.transition = transition
    panel.style.transform = way ? `translateX(${way}px)` : ''
    const shade = panel.previousElementSibling
    if (shade instanceof HTMLElement && shade.dataset.slot === 'sheet-overlay')
      shade.style.opacity = way ? String(1 + way / panel.offsetWidth) : ''
  }

  function touchstart(event: TouchEvent) {
    const [touch] = event.touches
    from = touch && event.touches.length === 1 ? { x: touch.clientX, y: touch.clientY } : null
    last = { x: touch?.clientX ?? 0, time: event.timeStamp, speed: 0 }
    held = false
    way = 0
  }

  function touchmove(event: TouchEvent) {
    const [touch] = event.touches
    if (!from || !touch) return
    const x = touch.clientX - from.x
    if (!held) {
      const y = Math.abs(touch.clientY - from.y)
      if (Math.max(Math.abs(x), y) < 8) return
      // Up and down is scrolling, for as long as this finger stays.
      if (y >= Math.abs(x)) {
        from = null
        return
      }
      held = true
    }
    const time = Math.max(1, event.timeStamp - last.time)
    last = { x: touch.clientX, time: event.timeStamp, speed: (touch.clientX - last.x) / time }
    way = Math.min(0, x)
    show(panelOf(event), 'none')
  }

  function touchend(event: TouchEvent) {
    from = null
    if (!held) return
    held = false
    const panel = panelOf(event)
    const flick = Math.abs(last.speed) > 0.4
    if (event.type === 'touchend' && (flick ? last.speed < 0 : -way > panel.offsetWidth / 3))
      return close()
    way = 0
    show(panel, 'transform 0.2s ease-out')
  }

  return { touchstart, touchmove, touchend, touchcancel: touchend }
}
