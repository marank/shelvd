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

/** The text to show and its language: the reader's, else the app's, else any (as the
 * server picks it). A regional one ("pt-BR") stands in for its language. */
export function textFor(texts: Texts, locale: string): { text: string; language: string } {
  const written = Object.keys(texts).filter((code) => texts[code]?.trim())
  const language =
    [locale, ...LOCALES]
      .map((asked) =>
        written.includes(asked) ? asked : written.find((code) => code.split('-')[0] === asked),
      )
      .find(Boolean) ??
    written[0] ??
    ''
  return { text: texts[language]?.trim() ?? '', language }
}

/** The languages offered for a text: ISO 639-1. Any other code can be typed ("pt-BR"). */
const CODES =
  'af am ar az be bg bn bs ca cs cy da de el en eo es et eu fa fi fo fr ga gd gl gu he hi hr hu hy id is it ja ka kk km kn ko ky la lb lo lt lv mk ml mn mr ms mt my nb ne nl nn pa pl ps pt ro ru rw se si sk sl so sq sr sv sw ta te tg th tk tr tt uk ur uz vi yi zh zu'.split(
    ' ',
  )
const CODE = /^[a-z]{2,3}(-[a-z0-9]{2,8})*$/i

export interface Language {
  code: string
  name: string
}
/** Languages to choose from that match what is typed – their name here, their own name or
 * their code –, the app's first, then by name; without those in `taken`. */
export function languagesFor(typed: string, locale: string, taken: string[]): Language[] {
  const wanted = typed.trim().toLowerCase()
  const free = (code: string) => !taken.includes(code)
  const found = CODES.filter(free)
    .map((code) => ({ code, name: languageName(code, locale) }))
    .filter(({ code, name }) =>
      [name, languageName(code, code), code].some((s) => s.toLowerCase().includes(wanted)),
    )
    .sort((a, b) => a.name.localeCompare(b.name, locale))
  const app = (l: Language) => (LOCALES as readonly string[]).includes(l.code)
  const list = [...found.filter(app), ...found.filter((l) => !app(l))]
  if (!CODE.test(typed.trim()) || !wanted.includes('-')) return list
  let code: string
  try {
    code = Intl.getCanonicalLocales(typed.trim())[0]!
  } catch {
    return list
  }
  return free(code) ? [{ code, name: languageName(code, locale) }, ...list] : list
}
