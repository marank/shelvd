const EASE = 'cubic-bezier(0, 0, 0.2, 1)'

/** Plays keyframes that a phone animates beside the page's own work – transforms, opacity,
 * clipping, nothing that needs a new layout –, so nothing stutters while it renders. */
export function play(el: HTMLElement, frames: Keyframe[], ms: number): void {
  // jsdom has no animations.
  if (!('animate' in el)) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  el.animate(frames, { duration: ms, easing: EASE })
}

/** Lets an element arrive at its place `from` a transform. */
export function slide(el: HTMLElement | null | undefined, from: Keyframe, ms: number): void {
  if (el) play(el, [from, { transform: 'none', opacity: 1 }], ms)
}
