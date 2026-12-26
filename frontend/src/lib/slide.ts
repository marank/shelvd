const EASE = 'cubic-bezier(0, 0, 0.2, 1)'

/** Lets an element arrive at its place `from` a transform. Only transform and opacity move:
 * these a phone animates beside the page's own work, so nothing stutters while it renders. */
export function slide(el: HTMLElement | null | undefined, from: Keyframe, ms: number): void {
  // jsdom has no animations.
  if (!el || !('animate' in el)) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  el.animate([from, { transform: 'none', opacity: 1 }], { duration: ms, easing: EASE })
}
