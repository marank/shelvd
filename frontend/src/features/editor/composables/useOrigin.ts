import { useI18n } from 'vue-i18n'
import type { FieldLevel } from '@/lib/itemFields'
import type { Texts } from '@/lib/texts'
import { useEditor } from './useEditor'

const ORDER: FieldLevel[] = ['work', 'release', 'item']

/** Title and cover sit on every level: the copy's wins over the release's, that one over the
 * game's; a release takes a few other values from its game too. */
export function useOrigin() {
  const { t } = useI18n()
  const editor = useEditor()
  const has = (level: FieldLevel, of: 'title' | 'cover') =>
    of === 'title' ? !!editor.ownTitle(level) : editor.ownCover(level)

  /** The copy that shows its own cover instead of its release's. Nothing of the kind at the
   * game: it speaks for all releases, not for the chosen one. */
  const below = (level: FieldLevel) =>
    level === 'release' && editor.ids.value.item && has('item', 'cover') ? 'item' : undefined

  const above = (level: FieldLevel, of: 'title' | 'cover') =>
    ORDER.slice(0, ORDER.indexOf(level))
      .filter((other) => has(other, of))
      .at(-1)

  /** What the game gives its releases besides title and cover, in words: the year shown
   * without a date of their own, the studios without others of their own. */
  function ofGame(name: string) {
    const work = editor.workForm(editor.workId.value)
    if (name === 'date') return work.first_release_date.release_date?.slice(0, 4) ?? ''
    if (name === 'release_developers')
      return work.developers.map((company) => company.name).join(', ')
    return ''
  }
  function replaced(name: string) {
    const release = editor.releaseForm(editor.ids.value.release)
    if (name === 'date')
      return !!release.date.release_date || release.date.release_precision === 'tba'
    return name === 'release_developers' && release.release_developers.length > 0
  }
  const written = (texts: Texts) =>
    Object.fromEntries(Object.entries(texts).filter(([, text]) => text.trim()))
  /** A level's own descriptions, by language. */
  function ownTexts(level: FieldLevel): Texts {
    const id = editor.ids.value[level]
    if (!id) return {}
    if (level === 'work') return written(editor.workForm(id).summaries)
    return written(
      level === 'release' ? editor.releaseForm(id).summaries : editor.itemForm(id).summaries,
    )
  }
  /** What the levels above say, language by language: the nearest one's. */
  const textsAbove = (level: FieldLevel): Texts =>
    Object.assign({}, ...ORDER.slice(0, ORDER.indexOf(level)).map(ownTexts)) as Texts

  /** The game's value while the release's field is empty: its placeholder. */
  const gameValue = (name: string) => (replaced(name) ? '' : ofGame(name))

  /** The level above that has a value for this field, and whether this one replaces it. */
  function inheritance(
    level: FieldLevel,
    name: string,
  ): { from: FieldLevel; replaced: boolean } | undefined {
    if (level === 'work') return undefined
    if (name === 'title' || name === 'cover') {
      const from = above(level, name)
      return from && { from, replaced: has(level, name) }
    }
    if (name === 'summaries') {
      const from = ORDER.slice(0, ORDER.indexOf(level))
        .filter((other) => Object.keys(ownTexts(other)).length)
        .at(-1)
      const own = ownTexts(level)
      return from && { from, replaced: Object.keys(textsAbove(level)).every((code) => own[code]) }
    }
    return level === 'release' && ofGame(name)
      ? { from: 'work', replaced: replaced(name) }
      : undefined
  }

  /** Whether a level has a cover of its own, and whose shows if it has none. */
  function origin(level: FieldLevel): { own: string; shown: string } {
    if (has(level, 'cover'))
      return { own: t(`editor.origin.${level === 'work' ? 'general' : 'own'}`), shown: '' }
    const from = above(level, 'cover')
    // A game shows its earliest release's (Work.shown_cover).
    const lent = level === 'work' && editor.work.value?.cover_url
    return {
      own: t('editor.origin.none'),
      shown: from ? t(`editor.origin.shown.${from}`) : lent ? t('editor.origin.shown.lent') : '',
    }
  }
  return { below, gameValue, inheritance, origin, textsAbove }
}
