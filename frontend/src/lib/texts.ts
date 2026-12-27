/** Texts kept once per language ({ de: …, en: … }): descriptions. */
import { LOCALES } from '@/i18n'
import { languageName } from './displayNames'

export type Texts = Record<string, string>

/** One text for every language of the app, empty where there is none – to bind inputs to. */
export const textsOf = (texts: Texts = {}): Texts =>
  Object.fromEntries(LOCALES.map((code) => [code, texts[code] ?? '']))

/** The name of the language a text is shown in when it isn't the reader's, else ''. */
export const otherLanguage = (code: string, locale: string) =>
  code && code !== locale ? languageName(code, locale) : ''
