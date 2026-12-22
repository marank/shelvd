import { useI18n } from 'vue-i18n'
import type { Item, Release } from '@/api/types'

/** How a release and a copy are called in the tree and the list of changes. */
export function useEditorLabels() {
  const { t } = useI18n()
  const release = (r: Release) =>
    [r.platform.short_name || r.platform.name, t(`choices.region.${r.region}`), r.edition]
      .filter(Boolean)
      .join(' · ')
  /** `number`: its place among several copies of the release, 0 = the only one. */
  const copy = (item: Item, number = 0) =>
    [
      number ? `${t('levels.item')} ${number}` : t('levels.item'),
      item.location?.name,
      item.owner?.name,
      item.status === 'sold' && t('choices.status.sold'),
    ]
      .filter(Boolean)
      .join(' · ')
  /** On its own, without the release above it. */
  const fullCopy = (item: Item) =>
    [release(item.release), item.location?.name].filter(Boolean).join(' · ')
  return { release, copy, fullCopy }
}
