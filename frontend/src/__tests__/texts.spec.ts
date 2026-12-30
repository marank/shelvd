import { describe, expect, it } from 'vitest'
import { languagesFor, textFor } from '@/lib/texts'

describe('texts per language', () => {
  it('shows the reader’s, else the app’s, else any', () => {
    const texts = { en: 'Colour', 'pt-BR': 'Cor', fr: '' }
    expect(textFor(texts, 'pt')).toEqual({ text: 'Cor', language: 'pt-BR' })
    expect(textFor(texts, 'fr')).toEqual({ text: 'Colour', language: 'en' })
    expect(textFor({ ja: '色' }, 'de').language).toBe('ja')
    expect(textFor({}, 'de')).toEqual({ text: '', language: '' })
  })

  it('offers languages by name, own name or code', () => {
    const codes = (typed: string, taken: string[] = []) =>
      languagesFor(typed, 'en', taken).map((l) => l.code)
    expect(codes('').slice(0, 2).sort()).toEqual(['de', 'en'])
    expect(codes('french')).toEqual(['fr'])
    expect(codes('français')).toEqual(['fr'])
    expect(codes('french', ['fr'])).toEqual([])
    expect(codes('pt-br')[0]).toBe('pt-BR')
  })
})
