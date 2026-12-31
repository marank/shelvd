/**
 * Where a wish stands – on its way, to be bought, not out yet – and, for the latter, when it
 * comes, like a release calendar: month by month, coarse dates (quarter, half, year) at the
 * end of their year, TBA last. Worked out from the dates of today, never stored.
 */
import type { Tracking } from '@/api/types'

export type Stage = 'onTheWay' | 'wanted' | 'coming'
export const STAGES: Stage[] = ['onTheWay', 'wanted', 'coming']

const FINE = new Set(['day', 'week', 'month'])

/** A date nobody knows doesn't make a game one that isn't out: only TBA says so. */
export function stageOf({ status, release }: Tracking): Stage {
  if (status !== 'watching') return 'onTheWay'
  const coming =
    release.release_precision === 'tba' || (!!release.release_date && !release.is_released)
  return coming ? 'coming' : 'wanted'
}

/** The period a release comes in; no label without a date. The keys are in order. */
export function periodOf({ release }: Tracking, locale: string): { key: string; label: string } {
  const date = release.release_date
  if (release.release_precision === 'tba' || !date) return { key: 'tba', label: '' }
  const year = date.slice(0, 4)
  // Coarse: after December of its year.
  if (!FINE.has(release.release_precision)) return { key: `${year}-13`, label: year }
  const key = release.sort_date.slice(0, 7)
  const [y, m] = key.split('-').map(Number)
  const label = new Intl.DateTimeFormat(locale, { month: 'long', year: 'numeric' }).format(
    new Date(y!, m! - 1, 1),
  )
  return { key, label }
}
