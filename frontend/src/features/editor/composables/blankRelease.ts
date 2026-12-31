import type { Platform, Release, Work } from '@/api/types'

/** The id of the release being added, until it is saved. */
export const NEW = 'new'

/** A further release of a game with nothing entered yet; `name` stands where its platform's
 * will. What the server fills in when it is saved is the same here. */
export function blankRelease(work: Work, name: string): Release {
  const platform: Platform = {
    id: '',
    name,
    short_name: '',
    slug: '',
    manufacturer: '',
    media_type: work.media_type,
    release_year: null,
    color: '',
    icon: '',
    icon_url: null,
    icon_dark: false,
    frame: null,
  }
  return {
    id: NEW,
    title: work.title,
    work_id: work.id,
    work_title: work.title,
    platform,
    region: 'pal',
    edition: '',
    age_rating: '',
    product_code: '',
    release_number: null,
    series: work.series,
    franchises: work.franchises,
    first_release_date: work.first_release_date,
    first_release_precision: work.first_release_precision,
    release_date: null,
    release_precision: 'day',
    sort_date: '',
    is_released: false,
    year: null,
    publisher: null,
    developers: work.developers,
    release_developers: [],
    genres: work.genres,
    summary: work.summary,
    summaries: {},
    remarks: {},
    summary_language: work.summary_language,
    game_modes: work.game_modes,
    perspectives: work.perspectives,
    languages: work.languages,
    players_offline: null,
    players_online: null,
    cover_url: work.has_cover ? work.cover_url : null,
    cover_aspect: work.has_cover ? work.cover_aspect : null,
    cover_source: '',
    cover_from_game: work.has_cover,
    barcodes: [],
    pending_barcodes: [],
    review_status: 'approved',
    can_edit: true,
    facts: {},
    play_times: null,
  }
}
