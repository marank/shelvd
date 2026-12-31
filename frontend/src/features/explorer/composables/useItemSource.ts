import type { Item } from '@/api/types'
import type { Source } from '@/components/browse/source'
import { coverFrame } from '@/lib/coverFrame'
import {
  isMono,
  isNumeric,
  useFieldLabel,
  useFieldValue,
  type ItemFieldKey,
} from '@/lib/itemFields'

/** A library's copies for the collection: every field there is, sorted and split into
 * sections by the server. */
export function useItemSource(): Source<Item, ItemFieldKey> {
  return {
    id: (item) => item.id,
    title: (item) => item.title,
    titleKey: 'game.title',
    cover: (item) => ({
      src: item.cover_url,
      aspect: item.cover_aspect,
      frame: coverFrame(item.release),
      manufacturer: item.release.platform.manufacturer,
    }),
    label: useFieldLabel(),
    text: useFieldValue(),
    mono: isMono,
    numeric: isNumeric,
  }
}
