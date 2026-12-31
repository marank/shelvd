import { afterEach, describe, expect, it, vi } from 'vitest'
import { effectScope, ref } from 'vue'
import type { Group } from '../source'
import { firstOf, useGradual } from '../useGradual'

const group = (key: string, count: number, more: Partial<Group<number>> = {}): Group<number> => ({
  key,
  entries: Array.from({ length: count }, (_, i) => i),
  open: true,
  ...more,
})
const sizes = (groups: Group<number>[]) => groups.map(({ key, entries }) => [key, entries.length])

describe('a long list in steps', () => {
  afterEach(() => void vi.useRealTimers())

  it('takes the first entries, whatever is folded in', () => {
    const folded = group('b', 50, { open: false })
    expect(sizes(firstOf([group('a', 4), folded, group('c', 9), group('d', 1)], 10))).toEqual([
      ['a', 4],
      ['b', 50],
      ['c', 6],
    ])
    const outer = group('o', 8, { groups: [group('x', 5), group('y', 3)] })
    expect(sizes(firstOf([outer], 6)[0]!.groups!)).toEqual([
      ['x', 5],
      ['y', 1],
    ])
  })

  it('adds the rest once the page has faded in', () => {
    vi.useFakeTimers()
    const groups = ref([group('a', 300)])
    const pending = ref(false)
    const scope = effectScope()
    const shown = scope.run(() =>
      useGradual(
        () => groups.value,
        () => pending.value,
      ),
    )!
    expect(sizes(shown.value)).toEqual([['a', 120]])
    vi.advanceTimersByTime(300)
    expect(sizes(shown.value)).toEqual([['a', 120]])
    vi.advanceTimersByTime(60)
    expect(sizes(shown.value)).toEqual([['a', 240]])
    vi.advanceTimersByTime(20)
    expect(sizes(shown.value)).toEqual([['a', 300]])
    scope.stop()
  })
})
