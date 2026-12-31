import { nextTick } from 'vue'
import { play, slide } from '@/lib/slide'

const MS = 200
/** Down to where it shows; wider than it is, for what reaches to a phone's edges. */
const cut = (px: number) => ({ clipPath: `inset(0 -1rem ${px}px -1rem)` })

/**
 * Folds a section in or out: what comes after it glides to its new place, and what folds is
 * uncovered or covered at the same pace. Animating its height instead would lay out the
 * whole page anew for every frame. `change` is what folds it.
 */
export async function slideSections(root: HTMLElement | null, change: () => void): Promise<void> {
  const tops = () =>
    [...(root?.querySelectorAll<HTMLElement>('[data-section]') ?? [])].map(
      (section) => [section, section.getBoundingClientRect().top] as const,
    )
  const before = new Map(tops())
  change()
  await nextTick()
  const after = tops()
  const moved = new Map<Element, number>()
  for (const [section, now] of after) {
    const was = before.get(section)
    // Never farther than the screen is high; what is below it before and after stays put.
    if (was === undefined || Math.min(was, now) > innerHeight) continue
    const by = Math.max(-innerHeight, Math.min(innerHeight, was - now))
    moved.set(section, by)
    // One inside another section moves along with it.
    const outer = section.parentElement?.closest('[data-section]')
    const own = by - ((outer && moved.get(outer)) ?? 0)
    if (Math.abs(own) >= 1) slide(section, { transform: `translateY(${own}px)` }, MS)
  }
  for (const folding of root?.querySelectorAll<HTMLElement>('.fold-in, .fold-away') ?? []) {
    const height = folding.offsetHeight
    const frames = [cut(height), cut(Math.max(0, height - innerHeight))]
    play(folding, folding.matches('.fold-away') ? frames.reverse() : frames, MS)
  }
}
