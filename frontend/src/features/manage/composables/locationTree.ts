import { Armchair, DoorOpen, LibraryBig, MapPin, Package } from '@lucide/vue'
import type { Location, Schemas } from '@/api/types'
import { groupItems } from '@/lib/groupItems'
import { allValues } from '@/utils/enums'

export type LocationKind = Schemas['LocationKind']
export const LOCATION_KINDS = allValues<LocationKind>({
  room: true,
  furniture: true,
  shelf: true,
  box: true,
  other: true,
})

export const KIND_ICONS = {
  room: DoorOpen,
  furniture: Armchair,
  shelf: LibraryBig,
  box: Package,
  other: MapPin,
} as const

/** The library's copies at a place and in what stands there, as far as they are grouped so. */
export function itemsAt(libraryId: string, { id, kind, parent_id }: Location) {
  if (!parent_id) return groupItems(libraryId, 'location.room', id)
  const field =
    kind === 'shelf' ? 'location.shelf' : kind === 'box' ? 'location.box' : 'location.path'
  return groupItems(libraryId, field, id)
}

/** Ids of a place and everything below it (it can't be moved there). */
export function subtreeIds(locations: Location[], id: string): Set<string> {
  const result = new Set([id])
  let grew = true
  while (grew) {
    grew = false
    for (const l of locations) {
      if (l.parent_id && result.has(l.parent_id) && !result.has(l.id)) {
        result.add(l.id)
        grew = true
      }
    }
  }
  return result
}
