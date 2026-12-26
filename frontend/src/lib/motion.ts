/** What a page plays when it appears (main.css, `animate-in`). */
const ENTRANCES = ['appear', 'rise', 'enter']

/** Shows the page as it is, without its entrance: something else already leads there. */
export function skipEntrance(): void {
  const page = document.querySelector('.page')
  // jsdom has no animations.
  if (!page || !('getAnimations' in page)) return
  for (const animation of page.getAnimations({ subtree: true }))
    if ('animationName' in animation && ENTRANCES.includes(String(animation.animationName)))
      animation.finish()
}
