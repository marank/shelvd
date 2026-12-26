import { describe, expect, it } from 'vitest'
import { formatDate, todayIso } from '../composables/format'

describe('format helpers', () => {
  it('formats dates without shifting time zones', () => {
    expect(formatDate('2026-03-01', 'en')).toBe('Mar 1, 2026')
    expect(formatDate('2026-03-01', 'de')).toBe('01.03.2026')
    expect(formatDate(null, 'en')).toBe('')
    expect(formatDate('garbage', 'en')).toBe('garbage')
  })

  it('builds a local ISO date', () => {
    expect(todayIso(new Date(2026, 0, 5, 23, 59))).toBe('2026-01-05')
  })
})
