import { toValue, watch, type MaybeRefOrGetter } from 'vue'

/**
 * Keeps the list where it is when the detail column opens or closes: the cards are laid out
 * anew for the other width, and the one that was tapped would end up far out of sight.
 *
 * `selected` is the copy in the column (none: closed), `width` the list's measured width.
 */
export function useKeepPlace(options: {
  scroller: MaybeRefOrGetter<HTMLElement | null>
  selected: MaybeRefOrGetter<string | undefined>
  width: MaybeRefOrGetter<number>
}) {
  let place: { id: string; top: number } | undefined
  const find = (scroller: HTMLElement, id: string) =>
    scroller.querySelector<HTMLElement>(`[data-item-id="${id}"]`)

  // Before the page changes: where the card is, or the first one in sight.
  watch(
    () => toValue(options.selected),
    (now, before) => {
      const scroller = toValue(options.scroller)
      if (!scroller || !!now === !!before) return
      const { top, bottom } = scroller.getBoundingClientRect()
      const inSight = (card: HTMLElement | null) => {
        const box = card?.getBoundingClientRect()
        return !!box && box.bottom > top && box.top < bottom
      }
      const own = find(scroller, (now ?? before)!)
      const card = inSight(own)
        ? own
        : [...scroller.querySelectorAll<HTMLElement>('[data-item-id]')].find(inSight)
      if (!card) return
      place = { id: card.dataset.itemId!, top: card.getBoundingClientRect().top }
      // The browser's own attempt would come on top of ours.
      scroller.style.overflowAnchor = 'none'
    },
  )
  // Once the cards have their new widths, still before anything is painted.
  watch(
    () => toValue(options.width),
    () => {
      const scroller = toValue(options.scroller)
      if (!place || !scroller) return
      const card = find(scroller, place.id)
      if (card) scroller.scrollTop += card.getBoundingClientRect().top - place.top
      place = undefined
      requestAnimationFrame(() => scroller.style.removeProperty('overflow-anchor'))
    },
    { flush: 'post' },
  )
}
