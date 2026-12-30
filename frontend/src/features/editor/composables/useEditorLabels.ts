import { useI18n } from 'vue-i18n'
import type { Item, Release } from '@/api/types'

/** How a release and a copy are called in the tree and the list of changes. */
export function useEditorLabels() {
  const { t } = useI18n()
  const release = (r: Release) =>
    [r.platform.short_name || r.platform.name, t(`choices.region.${r.region}`), r.edition]
      .filter(Boolean)
      .join(' · ')
  /** Below the platform's name. */
  const box = (r: Release) =>
    [t(`choices.region.${r.region}`), r.edition].filter(Boolean).join(' · ')
  const boxOfCopy = (item: Item) =>
    [box(item.release), item.location?.name].filter(Boolean).join(' · ')
  /** How many there are and for what. */
  const releases = (all: Release[]) =>
    [
      t('editor.releases', { n: all.length }, all.length),
      [...new Set(all.map((r) => r.platform.short_name || r.platform.name))].join(', '),
    ]
      .filter(Boolean)
      .join(' · ')
  /** What tells a copy from the others. */
  const copy = (item: Item) =>
    [
      t(`choices.format.${item.format}`),
      item.condition && t(`choices.condition.${item.condition}`),
      item.location?.name,
      item.owner?.name,
      item.status === 'sold' && t('choices.status.sold'),
    ]
      .filter(Boolean)
      .join(' · ')
  /** On its own, without the release above it. */
  const fullCopy = (item: Item) =>
    [release(item.release), item.location?.name].filter(Boolean).join(' · ')
  return { release, releases, box, boxOfCopy, copy, fullCopy }
}
