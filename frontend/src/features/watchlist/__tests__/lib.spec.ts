import { describe, expect, it } from 'vitest'
import type { Release } from '@/api/types'
import { formatDay, formatPrice, today } from '../lib/format'
import { periodOf, stageOf } from '../lib/groups'
import { tracking, upcoming } from './fixtures'

const entry = (id: string, overrides: Parameters<typeof upcoming>[0]) =>
  tracking({ id, release: upcoming({ title: id, ...overrides }) })

describe('where a wish stands', () => {
  it('puts coarse dates after the months of their year', () => {
    const at = (release_precision: Release['release_precision'], date: string | null, end = date) =>
      periodOf(
        entry('x', { release_precision, release_date: date, sort_date: end ?? '9999-12-31' }),
        'en',
      )
    const periods = [
      at('week', '2026-11-09'),
      at('day', '2026-11-20'),
      at('half', '2026-07-01', '2026-12-31'),
      at('day', '2027-01-05'),
      at('year', '2027-01-01', '2027-12-31'),
      at('tba', null),
    ]
    expect(periods.map((p) => p.label)).toEqual([
      'November 2026',
      'November 2026',
      '2026',
      'January 2027',
      '2027',
      '',
    ])
    const order = periods.map((p) => p.key)
    expect([...order].sort()).toEqual(order)
  })

  it('keeps what is on its way, can be bought or is still to come apart', () => {
    const out = { release_date: '2020-01-01', sort_date: '2020-01-01', is_released: true }
    expect(stageOf(entry('out', out))).toBe('wanted')
    expect(stageOf(entry('soon', {}))).toBe('coming')
    expect(stageOf({ ...entry('ordered', {}), status: 'preordered' })).toBe('onTheWay')
    expect(stageOf({ ...entry('paid', out), status: 'bought' })).toBe('onTheWay')
    // Nobody entered a date: that doesn't make it a game to come.
    expect(stageOf(entry('unknown', { release_precision: 'day', release_date: null }))).toBe(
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
