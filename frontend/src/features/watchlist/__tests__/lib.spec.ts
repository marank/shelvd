import { describe, expect, it } from 'vitest'
import { formatDay, formatPrice, today } from '../lib/format'
import { sectionOf, wishSections } from '../lib/groups'
import { tracking, upcoming } from './fixtures'

const entry = (id: string, overrides: Parameters<typeof upcoming>[0]) =>
  tracking({ id, release: upcoming({ title: id, ...overrides }) })

describe('wishSections', () => {
  it('orders months, coarse years and TBA; sorts by date then title', () => {
    const [coming] = wishSections(
      [
        entry('b-week', {
          release_precision: 'week',
          release_date: '2026-11-09',
          sort_date: '2026-11-09',
        }),
        entry('a-window', {
          release_precision: 'window',
          release_date: '2026-11-09',
          release_date_end: '2026-11-20',
          sort_date: '2026-11-09',
        }),
        entry('half', {
          release_precision: 'half',
          release_date: '2026-07-01',
          sort_date: '2026-12-31',
        }),
        entry('jan', {
          release_precision: 'day',
          release_date: '2027-01-05',
          sort_date: '2027-01-05',
        }),
        entry('no-date', { release_precision: 'tba', release_date: null, sort_date: '9999-12-31' }),
        entry('year', {
          release_precision: 'year',
          release_date: '2027-01-01',
          sort_date: '2027-12-31',
        }),
      ],
      'en',
    )
    expect(coming!.dates.map((g) => [g.kind, g.label, g.entries.map((e) => e.id)])).toEqual([
      ['month', 'November 2026', ['a-window', 'b-week']],
      ['year', '2026', ['half']],
      ['month', 'January 2027', ['jan']],
      ['year', '2027', ['year']],
      ['tba', '', ['no-date']],
    ])
  })

  it('keeps what is on its way, can be bought or is still to come apart', () => {
    const out = { release_date: '2020-01-01', sort_date: '2020-01-01', is_released: true }
    const wishes = [
      entry('zelda', out),
      entry('mario', out),
      entry('soon', {}),
      { ...entry('ordered', {}), status: 'preordered' as const },
      { ...entry('paid', out), status: 'bought' as const },
    ]
    expect(wishSections(wishes, 'en').map((s) => [s.kind, s.entries.map((e) => e.id)])).toEqual([
      ['onTheWay', ['paid', 'ordered']],
      ['wanted', ['mario', 'zelda']],
      ['coming', ['soon']],
    ])
    expect(wishSections([], 'en')).toEqual([])
    // Nobody entered a date: that doesn't make it a game to come.
    expect(sectionOf(entry('unknown', { release_precision: 'day', release_date: null }))).toBe(
      'wanted',
    )
  })
})

describe('format helpers', () => {
  it('formats prices, days and today', () => {
    expect(formatPrice(null, 'de')).toBe('')
    expect(formatPrice('', 'de')).toBe('')
    expect(formatPrice('abc', 'de')).toBe('abc')
    expect(formatPrice('59.9', 'de')).toMatch(/59,90\s€/)
    expect(formatDay('2026-01-02', 'de')).toBe('02.01.2026')
    expect(today(new Date(2026, 0, 2))).toBe('2026-01-02')
  })
})
