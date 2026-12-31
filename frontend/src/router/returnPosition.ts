import { nextTick } from 'vue'
import type { Router } from 'vue-router'
import { skipEntrance } from '@/lib/motion'

/** How long a list may take to load up to where it was. */
const PATIENCE = 5000
/** Frames it has to stay there: covers and columns are still being laid out. */
const STEADY = 10
/** Whoever does one of these wants to go somewhere else. */
const TAKE_OVER = ['wheel', 'touchstart', 'pointerdown', 'keydown'] as const

/** What scrolls on a page: the part it marks, else the frame around every page. */
const scroller = () =>
  document.querySelector('.page [data-scroller]') ?? document.querySelector('.page')

/** Whether a page is on its way back to where it was left. */
let bringing = false
export const isReturning = () => bringing

/** Brings the page back to `top`, as soon as it is long enough. Returns how to stop that. */
function bringBack(top: number): () => void {
  const end = performance.now() + PATIENCE
  let steady = 0
  let frame = 0
  const stop = () => {
    bringing = false
    cancelAnimationFrame(frame)
    for (const name of TAKE_OVER) window.removeEventListener(name, stop, true)
  }
  const step = () => {
    const element = scroller()
    if (element) {
      steady = Math.abs(element.scrollTop - top) <= 1 ? steady + 1 : 0
      if (!steady) element.scrollTop = top
    }
    if (steady > STEADY || performance.now() > end) stop()
    else frame = requestAnimationFrame(step)
  }
  for (const name of TAKE_OVER)
    window.addEventListener(name, stop, { capture: true, passive: true })
  step()
  skipEntrance()
  return stop
}

/** Back and forward lead to where a page was left. The window never scrolls (each page has
 * its own scrolling part), so the browser and the router can't do it. */
export function installReturnPosition(router: Router): void {
  const history = router.options.history
  /** By place in the browser's history and address: one address can be there twice. */
  const positions = new Map<string, number>()
  const key = (path: string) => `${Number(history.state.position ?? 0)} ${path}`
  let current = ''
  let returning = false
  let stop = () => {}

  history.listen(() => {
    returning = true
  })
  router.beforeResolve(() => {
    positions.set(current, scroller()?.scrollTop ?? 0)
  })
  router.afterEach((to, _from, failure) => {
    const back = returning
    returning = false
    if (failure) return
    current = key(to.fullPath)
    stop()
    const top = back ? positions.get(current) : undefined
    bringing = !!top
    if (top) void nextTick(() => (stop = bringBack(top)))
  })
}
