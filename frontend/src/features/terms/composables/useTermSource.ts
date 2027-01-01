import { toValue, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'
import { localSource } from '@/components/browse/source'
import { countryName } from '@/lib/displayNames'
import { initial } from '@/lib/utils'
import { termPage, type TermKind } from '@/lib/terms'
import type { TermListEntry } from './useTermPages'

/** Companies, genres, franchises or series for the collection; only companies have a country
 * and a year. `inLibrary`: what uses them are its copies, not the catalog's games. */
export function useTermSource(
  kind: MaybeRefOrGetter<TermKind>,
  inLibrary: MaybeRefOrGetter<boolean>,
) {
  const { t, locale } = useI18n()
  const country = (term: TermListEntry) =>
    term.country ? countryName(term.country, locale.value) : ''
  const companies = () => toValue(kind) === 'companies'
  return localSource(
    {
      id: (term: TermListEntry) => term.id,
      title: (term) => term.name,
      titleKey: 'name',
      to: (term) => termPage(toValue(kind), term.id),
    },
    () => ({
      name: {
        label: t('terms.name'),
        text: (term) => term.name,
        group: (term) => {
          const letter = initial(term.name)
          return { key: letter, label: letter }
        },
        groupLabel: t('itemFields.game.letter'),
      },
      country: {
        label: t('terms.details.country'),
        text: country,
        group: companies()
          ? (term) => ({ key: term.country, label: country(term) || t('groups.none') })
          : undefined,
      },
      founded: {
        label: t('terms.details.founded'),
        text: (term) => String(term.founded ?? ''),
        sort: (term) => term.founded,
        mono: true,
      },
      about: { label: t('terms.description'), text: (term) => term.summary },
      uses: {
        label: t(toValue(inLibrary) ? 'terms.copies' : 'terms.games'),
        text: (term) =>
          t(
            toValue(inLibrary) ? 'common.items' : `terms.${toValue(kind)}.usesShort`,
            { n: term.uses },
            term.uses,
          ),
        cell: (term) => String(term.uses),
        sort: (term) => term.uses,
        mono: true,
        numeric: true,
      },
    }),
  )
}
