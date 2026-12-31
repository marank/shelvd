import { useI18n } from 'vue-i18n'
import type { Release } from '@/api/types'
import { coverFrame } from '@/lib/coverFrame'
import {
  isMono,
  isNumeric,
  useFieldLabel,
  useFieldSortKey,
  useFieldValue,
  type ItemFieldKey,
} from '@/lib/itemFields'
import type { Field } from './source'

/** A release's cover for the collection. */
export const releaseCover = (release: Release) => ({
  src: release.cover_url,
  aspect: release.cover_aspect,
  frame: coverFrame(release),
  manufacturer: release.platform.manufacturer,
})

/** The library's fields of games and releases for lists of anything else that is about a
 * release; the keys in `sections` split a list, too. */
export function useReleaseFields() {
  const { t } = useI18n()
  const label = useFieldLabel()
  const { parts } = useFieldValue()
  const sortKey = useFieldSortKey()
  return <T, K extends ItemFieldKey>(
    release: (entry: T) => Release,
    keys: readonly K[],
    sections: readonly NoInfer<K>[] = [],
  ) => {
    const field = (key: K): Field<T> => {
      const text = (entry: T) => parts(key, release(entry)).join(', ')
      return {
        label: label(key),
        text,
        sort: (entry) => sortKey(key, release(entry)),
        group: sections.includes(key)
          ? (entry) => ({ key: text(entry), label: text(entry) || t('groups.none') })
          : undefined,
        mono: isMono(key),
        numeric: isNumeric(key),
      }
    }
    return Object.fromEntries(keys.map((key) => [key, field(key)])) as Record<K, Field<T>>
  }
}
