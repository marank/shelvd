import { nextTick } from 'vue'

/** The page stands still while it waits for the cover to arrive, so not for long. */
const PATIENCE = 400

async function arrival(): Promise<HTMLElement | null> {
  const end = performance.now() + PATIENCE
  for (;;) {
    await nextTick()
    const cover = document.querySelector<HTMLElement>('[data-fly-to]')
    if (cover || performance.now() > end) return cover
    // Not requestAnimationFrame: nothing is drawn during a view transition's update.
    await new Promise((resolve) => setTimeout(resolve, 16))
  }
}

/** Opens a page and lets the cover inside `from` fly to its place there (`data-fly-to`).
 * Without view transitions, or where less motion is wanted, the page just opens. */
export async function flyCover(from: Element | null, open: () => Promise<unknown>): Promise<void> {
  const cover = from?.querySelector<HTMLElement>('[data-testid="cover"]')
  if (
    !cover ||
    !('startViewTransition' in document) ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  ) {
    await open()
    return
  }
  const root = document.documentElement
  let target: HTMLElement | null = null
  root.dataset.flying = ''
  cover.style.viewTransitionName = 'cover'
  const transition = document.startViewTransition(async () => {
    await open()
    cover.style.viewTransitionName = ''
    target = await arrival()
    if (target) target.style.viewTransitionName = 'cover'
  })
  // A skipped transition (hidden tab, another one started) has opened the page all the same.
  transition.ready.catch(() => {})
  try {
    await transition.finished
  } finally {
    cover.style.viewTransitionName = ''
    ;(target as HTMLElement | null)?.style.removeProperty('view-transition-name')
    delete root.dataset.flying
  }
}
