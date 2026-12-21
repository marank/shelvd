import { onWatcherCleanup, toValue, watch, type MaybeRefOrGetter } from 'vue'

/** How far below the visible part the next page is asked for, in heights of the list. */
const AHEAD = 2

/**
 * Loads the next page of a scrolling list before its end comes into sight.
 *
 * `scroller` has to be the element that scrolls: a margin around the window would not count
 * inside it. An observer only speaks up on a change, so a new one looks again after every
 * page (`loaded`) – the end may still be near then, on a tall screen or after a quick scroll.
 */
export function useLoadAhead(options: {
  scroller: MaybeRefOrGetter<HTMLElement | null>
  end: MaybeRefOrGetter<HTMLElement | null>
  /** Whether there is more to load and nothing on its way. */
  ready: MaybeRefOrGetter<boolean>
  loaded: MaybeRefOrGetter<number>
  load: () => void
}) {
  watch(
    [
      () => toValue(options.scroller),
      () => toValue(options.end),
      () => toValue(options.ready),
      () => toValue(options.loaded),
    ] as const,
    ([scroller, end, ready]) => {
      if (!scroller || !end || !ready) return
      const observer = new IntersectionObserver(
        (entries) => {
          if (entries.some((entry) => entry.isIntersecting)) options.load()
        },
        { root: scroller, rootMargin: `0px 0px ${AHEAD * 100}% 0px` },
      )
      observer.observe(end)
      onWatcherCleanup(() => observer.disconnect())
    },
    { immediate: true, flush: 'post' },
  )
}
