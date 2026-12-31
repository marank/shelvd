import { computed, onScopeDispose, ref, watch } from 'vue'
import { isReturning } from '@/router/returnPosition'
import type { Group } from './source'

/** More than a large screen shows. */
const FIRST = 120
const STEP = 120
/** Until the page has faded in. */
const PAUSE = 350

/** The groups with no more than `limit` entries in sight; what is folded in costs nothing. */
export function firstOf<T>(groups: Group<T>[], limit: number): Group<T>[] {
  let left = limit
  const take = (group: Group<T>): Group<T>[] => {
    if (left <= 0) return []
    if (!group.open) return [group]
    if (group.groups) return [{ ...group, groups: group.groups.flatMap(take) }]
    const entries = group.entries.slice(0, left)
    left -= entries.length
    return [{ ...group, entries }]
  }
  return groups.flatMap(take)
}

/**
 * A long list in steps: first what a screen shows, the rest once the page has faded in.
 * Hundreds of tiles at once hold up the browser for as long as the fade takes, so it would
 * not be seen. Who comes back to a place further down gets all of it.
 */
export function useGradual<T>(groups: () => Group<T>[], pending: () => boolean) {
  const limit = ref(isReturning() ? Infinity : FIRST)
  const total = computed(() => groups().reduce((sum, { entries }) => sum + entries.length, 0))
  let timer: ReturnType<typeof setTimeout> | undefined
  const grow = (after: number) => {
    timer = setTimeout(() => {
      limit.value = limit.value + STEP < total.value ? limit.value + STEP : Infinity
      if (limit.value < Infinity) grow(16)
    }, after)
  }
  const stop = watch(
    () => !pending(),
    (ready) => {
      if (ready && limit.value < Infinity) grow(PAUSE)
    },
    { immediate: true },
  )
  onScopeDispose(() => {
    stop()
    clearTimeout(timer)
  })
  return computed(() => (limit.value < total.value ? firstOf(groups(), limit.value) : groups()))
}
