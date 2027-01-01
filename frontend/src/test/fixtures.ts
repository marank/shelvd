/** Small factories for API objects in tests. */
import type { Item, Library, Overview, Platform, Release, Work } from '@/api/types'

let counter = 0
const id = (prefix: string) => `${prefix}-${++counter}`

export const switchPlatform: Platform = {
  id: 'platform-switch',
  name: 'Nintendo Switch',
  short_name: 'Switch',
  slug: 'switch',
  manufacturer: 'Nintendo',
  media_type: 'game',
  release_year: 2017,
  color: '',
  icon: '',
  icon_url: null,
  icon_dark: false,
  frame: null,
}

export function makeLibrary(overrides: Partial<Library> = {}): Library {
  return {
    id: 'lib-1',
    name: 'Meine Spiele',
    description: '',
    descriptions: {},
    owner: 'alice',
    role: 'owner',
    item_count: 2,
    public_token: null,
    viewer_loans: 'status',
    created_at: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}

export function makeRelease(overrides: Partial<Release> = {}): Release {
  return {
    id: id('release'),
    title: 'Mario Kart 8 Deluxe',
    sort_title: overrides.title ?? 'Mario Kart 8 Deluxe',
    variant: null,
    work_id: id('work'),
    work_title: 'Mario Kart 8 Deluxe',
    platform: switchPlatform,
    region: 'pal',
    edition: '',
    age_rating: '',
    minimum_age: null,
    product_code: '',
    release_number: null,
    series: [],
    first_release_date: null,
    first_release_precision: 'day',
    facts: {},
    play_times: null,
    release_date: '2017-04-28',
    release_precision: 'day',
    sort_date: '2017-04-28',
    is_released: true,
    year: 2017,
    publisher: { id: 'company-nintendo', name: 'Nintendo' },
    developers: [{ id: 'company-epd', name: 'Nintendo EPD' }],
    release_developers: [],
    genres: [{ id: 'genre-racing', name: 'Racing' }],
    summary: 'Karts.',
    summary_language: 'en',
    summaries: {},
    remarks: {},
    cover_url: null,
    cover_aspect: null,
    cover_source: '',
    cover_from_game: false,
    barcodes: ['0045496420253'],
    franchises: [],
    game_modes: [],
    perspectives: [],
    languages: {},
    players_offline: null,
    players_online: null,
    pending_barcodes: [],
    review_status: 'approved',
    can_edit: true,
    ...overrides,
  }
}

export function makeItem(overrides: Partial<Item> = {}): Item {
  const release = overrides.release ?? makeRelease()
  return {
    id: id('item'),
    library_id: 'lib-1',
    title: release.title,
    cover_url: release.cover_url,
    cover_aspect: null,
    title_override: '',
    current_value: null,
    valued_on: null,
    sold_on: null,
    sold_price: null,
    tags: [],
    has_cover_override: false,
    overrides: [],
    release,
    format: 'physical',
    status: 'owned',
    condition: null,
    completeness: 'complete',
    played: {
      status: 'unplayed',
      completed: false,
      finished_on: null,
      anywhere: 'unplayed',
      rating: null,
    },
    location: null,
    owner: null,
    acquired_on: null,
    purchase_price: null,
    notes: '',
    remarks: {},
    active_loan: null,
    created_at: '2026-01-01T00:00:00Z',
    ...overrides,
  }
}

export function makeOverview(overrides: Partial<Overview> = {}): Overview {
  return {
    id: 'overview-1',
    name: 'Nach Plattform',
    group_by: ['platform'],
    section: '',
    filters: [],
    match: 'all',
    fields: {},
    sort: 'game.title',
    layout: 'grid',
    show_folders: true,
    position: 0,
    mine: true,
    owner: 'anna',
    shared: false,
    hidden: false,
    for_viewers: true,
    ...overrides,
  }
}

/** The calls every page inside the app layout makes (sidebar, topbar). */
export function layoutRoutes(library = makeLibrary(), overviews = [makeOverview()]) {
  return {
    'GET /api/libraries': [library],
    [`GET /api/libraries/${library.id}`]: library,
    [`GET /api/libraries/${library.id}/overviews`]: overviews,
    'GET /api/catalog/platforms': [switchPlatform],
  }
}

export function makeWork(overrides: Partial<Work> = {}): Work {
  return {
    id: 'work-1',
    title: 'Mario Kart 8 Deluxe',
    sort_title: '',
    media_type: 'game',
    variant: null,
    based_on: null,
    versions: [],
    parts: [],
    part_of: [],
    cover_release_id: null,
    summary: 'Karts.',
    summary_language: 'en',
    remarks: {},
    summaries: { en: 'Karts.' },
    series: [{ id: 'series-mk', name: 'Mario Kart' }],
    franchises: [],
    first_release_date: '2014-05-30',
    first_release_precision: 'day',
    genres: [{ id: 'genre-racing', name: 'Racing' }],
    developers: [{ id: 'company-epd', name: 'Nintendo EPD' }],
    game_modes: [],
    perspectives: [],
    languages: {},
    cover_url: null,
    cover_aspect: null,
    has_cover: false,
    external_ids: {},
    releases: [makeRelease({ id: 'rel-1', work_id: 'work-1' })],
    review_status: 'approved',
    can_edit: true,
    play_times: { source: 'manual', main: null, extra: null, complete: null },
    videos: [],
    ...overrides,
  }
}
