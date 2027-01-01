import type { Item, Release } from '@/api/types'

/** The id of the copy being added, until it is saved. */
export const NEW_ITEM = 'new-item'

/** A further copy of a release with nothing entered yet, as the server would add it. */
export function blankItem(release: Release, libraryId: string): Item {
  return {
    id: NEW_ITEM,
    library_id: libraryId,
    title: release.title,
    cover_url: release.cover_url,
    cover_aspect: release.cover_aspect,
    title_override: '',
    has_cover_override: false,
    release,
    overrides: [],
    format: 'physical',
    status: 'owned',
    condition: null,
    completeness: null,
    location: null,
    owner: null,
    acquired_on: null,
    purchase_price: null,
    current_value: null,
    valued_on: null,
    sold_on: null,
    sold_price: null,
    tags: [],
    notes: '',
    remarks: {},
    active_loan: null,
    played: {
      status: 'unplayed',
      completed: false,
      finished_on: null,
      anywhere: 'unplayed',
      rating: null,
    },
    created_at: '',
  }
}
