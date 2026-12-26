import { describe, expect, it } from 'vitest'
import { RIMS, rimFor } from '@/lib/imageTone'

describe('image tone', () => {
  it('never inverts a photo', () => {
    expect(rimFor('black', true)).toBe(RIMS.dark)
    expect(rimFor('white', true)).toBe(RIMS.light)
    expect(rimFor('dark', true)).toBe(RIMS.dark)
  })
})
