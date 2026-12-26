/**
 * The wishlist in three sections: what is on its way, what can be bought, and what isn't
 * out yet – the latter like a release calendar: month by month, coarse dates (quarter,
 * half, year) at the end of their year, TBA last.
 */
import type { Tracking } from '@/api/types'

export type SectionKind = 'onTheWay' | 'wanted' | 'coming'
type GroupKind = 'month' | 'year' | 'tba'

interface DateGroup {
  key: string
  kind: GroupKind
  /** Month groups: "November 2026"; year groups: "2027"; '' for tba. */
  label: string
  entries: Tracking[]
}

export interface WishSection {
  kind: SectionKind
  entries: Tracking[]
  /** Of what isn't out yet; empty for the others. */
  dates: DateGroup[]
}

const FINE = new Set(['day', 'week', 'month', 'window'])

/** A date nobody knows doesn't make a game one that isn't out: only TBA says so. */
export function sectionOf({ status, release }: Tracking): SectionKind {
  if (status !== 'watching') return 'onTheWay'
  const coming =
    release.release_precision === 'tba' || (!!release.release_date && !release.is_released)
  return coming ? 'coming' : 'wanted'
}

function placeOf({ release }: Tracking): { key: string; kind: GroupKind } {
  const date = release.release_date
  if (release.release_precision === 'tba' || !date) return { key: '9', kind: 'tba' }
  if (FINE.has(release.release_precision)) {
    return { key: `1-${release.sort_date.slice(0, 7)}`, kind: 'month' }
  }
  // Coarse: sorts after December of its year ("-13").
  return { key: `1-${date.slice(0, 4)}-13`, kind: 'year' }
}

function label(kind: GroupKind, key: string, locale: string): string {
  if (kind === 'month') {
    const [y, m] = key.slice(2).split('-').map(Number)
    return new Intl.DateTimeFormat(locale, { month: 'long', year: 'numeric' }).format(
      new Date(y!, m! - 1, 1),
    )
  }
  if (kind === 'year') return key.slice(2, 6)
  return ''
}

const byTitle = (a: Tracking, b: Tracking) => a.release.title.localeCompare(b.release.title)
const byDate = (a: Tracking, b: Tracking) =>
  a.release.sort_date.localeCompare(b.release.sort_date) || byTitle(a, b)

function byPeriod(entries: Tracking[], locale: string): DateGroup[] {
  const groups = new Map<string, DateGroup>()
  for (const entry of entries) {
    const { key, kind } = placeOf(entry)
    const group = groups.get(key) ?? { key, kind, label: label(kind, key, locale), entries: [] }
    group.entries.push(entry)
    groups.set(key, group)
  }
  return [...groups.values()].sort((a, b) => a.key.localeCompare(b.key))
}

/** The sections that have entries. */
export function wishSections(entries: Tracking[], locale: string): WishSection[] {
  const of = (kind: SectionKind) => entries.filter((entry) => sectionOf(entry) === kind)
  const coming = of('coming').sort(byDate)
  const sections: WishSection[] = [
    { kind: 'onTheWay', entries: of('onTheWay').sort(byDate), dates: [] },
    { kind: 'wanted', entries: of('wanted').sort(byTitle), dates: [] },
    { kind: 'coming', entries: coming, dates: byPeriod(coming, locale) },
  ]
  return sections.filter((section) => section.entries.length)
}
