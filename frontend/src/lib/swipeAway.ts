/**
 * Lets a finger push a panel off the edge it came from, to the left or down: listeners for the
 * panel or a part of it (`v-on`), whose `touch-action` leaves that direction alone (`pan-y`, so
 * that lists in it still scroll, or `none`). Let go past a third, or with a flick, it closes
 * from where it is; otherwise it slides back.
 */
export function swipeAway(close: () => void, to: 'left' | 'down' = 'left') {
  let from: { along: number; across: number } | null = null
  let last = { along: 0, time: 0, speed: 0 }
  /** How far it is pushed out, in px. */
  let way = 0
  let held = false

  const place = ({ clientX, clientY }: Touch) =>
    to === 'left' ? { along: -clientX, across: clientY } : { along: clientY, across: clientX }
  const panelOf = (event: TouchEvent) => {
    const part = event.currentTarget as HTMLElement
    return part.closest<HTMLElement>('[data-slot="sheet-content"]') ?? part
  }
  const sizeOf = (panel: HTMLElement) => (to === 'left' ? panel.offsetWidth : panel.offsetHeight)
  /** The panel and its backdrop, which clears as the panel leaves. */
  function show(panel: HTMLElement, transition: string) {
    const shift = to === 'left' ? `translateX(${-way}px)` : `translateY(${way}px)`
    panel.style.transition = transition
    panel.style.transform = way ? shift : ''
    const shade = panel.previousElementSibling
    if (shade instanceof HTMLElement && shade.dataset.slot === 'sheet-overlay')
      shade.style.opacity = way ? String(1 - way / sizeOf(panel)) : ''
  }

  function touchstart(event: TouchEvent) {
    const [touch] = event.touches
    from = touch && event.touches.length === 1 ? place(touch) : null
    last = { along: from?.along ?? 0, time: event.timeStamp, speed: 0 }
    held = false
    way = 0
  }

  function touchmove(event: TouchEvent) {
    const [touch] = event.touches
    if (!from || !touch) return
    const { along, across } = place(touch)
    const moved = along - from.along
    if (!held) {
      const aside = Math.abs(across - from.across)
      if (Math.max(Math.abs(moved), aside) < 8) return
      // The other way is scrolling, for as long as this finger stays.
      if (aside >= Math.abs(moved)) {
        from = null
        return
      }
      held = true
    }
    const time = Math.max(1, event.timeStamp - last.time)
    last = { along, time: event.timeStamp, speed: (along - last.along) / time }
    way = Math.max(0, moved)
    show(panelOf(event), 'none')
  }

  function touchend(event: TouchEvent) {
    from = null
    if (!held) return
    held = false
    const panel = panelOf(event)
    const flick = Math.abs(last.speed) > 0.4
    if (event.type === 'touchend' && (flick ? last.speed > 0 : way > sizeOf(panel) / 3))
      return close()
    way = 0
    show(panel, 'transform 0.2s ease-out')
  }

  return { touchstart, touchmove, touchend, touchcancel: touchend }
}
