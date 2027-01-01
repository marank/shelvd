/**
 * What the editor can change, and on which of the three levels it sits. Each entry says how
 * a value is read from the API object and what of a patch it becomes; what isn't a plain
 * value (covers: useCoverDraft; play status and rating, the person's: usePlayDraft) is only
 * named, so the search finds it.
 */
import type { Item, ItemPatch, Release, Schemas, Video, Work, WorkPatch } from '@/api/types'
import { splitList } from '@/features/works/composables/form'
import type { PickedWork } from '@/features/works/composables/pickedWork'
import { termRefs, type PickedTerm } from '@/features/works/composables/useTerms'
import type { FieldLevel } from '@/lib/itemFields'
import { firstRelease } from '@/lib/releaseDate'
import { textsOf, type Texts } from '@/lib/texts'

type ReleaseEdit = Omit<Schemas['ReleaseEdit'], 'id'>
export type EditorIn = Schemas['EditorIn']
export type Languages = NonNullable<WorkPatch['languages']>
type ReleaseDateValue = Pick<Release, 'release_precision' | 'release_date'>

interface Spec<Source, Patch, Value> {
  read: (source: Source) => Value
  write: (value: Value) => Patch
}
const spec =
  <Source, Patch>() =>
  <Value>(
    read: (source: Source) => Value,
    write: (value: Value) => Patch,
  ): Spec<Source, Patch, Value> => ({ read, write })

/** Inputs of type number hand over numbers, "" when empty. */
type Numeric = string | number
const text = (value: Numeric | null | undefined): Numeric => value ?? ''
const amount = (value: Numeric) => (value === '' ? null : String(Number(value)))
const count = (value: Numeric) => (value === '' ? null : Number(value))
/** Play times entered by hand, in hours; '' = not entered. */
export interface PlayTimesForm {
  main: Numeric
  extra: Numeric
  complete: Numeric
}
/** A trailer; `source` says whose it is ("manual": an admin's). */
export type VideoForm = Omit<Video, 'id'>
const terms = (list: PickedTerm[]): PickedTerm[] => list.map(({ id, name }) => ({ id, name }))

const games = (list: PickedWork[]): PickedWork[] => list.map(({ id, title }) => ({ id, title }))

const trimmed = (texts: Texts): Texts =>
  Object.fromEntries(Object.entries(texts).map(([code, text]) => [code, text.trim()]))

const work = spec<Work, WorkPatch>()
const WORK = {
  title: work(
    (w) => w.title,
    (v) => ({ title: v.trim() }),
  ),
  sort_title: work(
    (w) => w.sort_title,
    (v) => ({ sort_title: v.trim() }),
  ),
  cover_release_id: work(
    (w) => w.cover_release_id,
    (v) => ({ cover_release_id: v }),
  ),
  variant: work(
    (w): string | null => w.variant,
    (v) => ({ variant: v as Work['variant'] }),
  ),
  based_on_id: work(
    (w) => games(w.based_on ? [w.based_on] : []),
    (v) => ({ based_on_id: v[0]?.id ?? null }),
  ),
  part_ids: work(
    (w) => games(w.parts),
    (v) => ({ part_ids: v.map((part) => part.id) }),
  ),
  media_type: work(
    (w): string | null => w.media_type,
    (v) => ({ media_type: v as Work['media_type'] }),
  ),
  franchises: work(
    (w) => terms(w.franchises),
    (v) => ({ franchises: termRefs(v) }),
  ),
  series: work(
    (w) => terms(w.series),
    (v) => ({ series: termRefs(v) }),
  ),
  first_release_date: work(firstRelease, (v) => ({
    first_release_precision: v.release_precision,
    first_release_date: v.release_date,
  })),
  developers: work(
    (w) => terms(w.developers),
    (v) => ({ developers: termRefs(v) }),
  ),
  genres: work(
    (w) => terms(w.genres),
    (v) => ({ genres: termRefs(v) }),
  ),
  game_modes: work(
    (w) => w.game_modes,
    (v) => ({ game_modes: v }),
  ),
  perspectives: work(
    (w) => w.perspectives,
    (v) => ({ perspectives: v }),
  ),
  languages: work(
    (w) => w.languages as Languages,
    // A language with nothing ticked isn't one of the game's.
    (v) => ({ languages: Object.fromEntries(Object.entries(v).filter(([, k]) => k.length)) }),
  ),
  play_times: work(
    (w): PlayTimesForm => ({
      main: text(w.play_times.main),
      extra: text(w.play_times.extra),
      complete: text(w.play_times.complete),
    }),
    (v) => ({
      play_times: { main: count(v.main), extra: count(v.extra), complete: count(v.complete) },
    }),
  ),
  summaries: work(
    (w) => textsOf(w.summaries),
    (v) => ({ summaries: trimmed(v) }),
  ),
  remarks: work(
    (w) => textsOf(w.remarks),
    (v) => ({ remarks: trimmed(v) }),
  ),

  videos: work(
    (w): VideoForm[] =>
      w.videos.map(({ youtube_id, name, hidden, source }) => ({
        youtube_id,
        name,
        hidden,
        source,
      })),
    (v) => ({
      videos: v.map(({ youtube_id, name, hidden }) => ({ youtube_id, name: name.trim(), hidden })),
    }),
  ),
}

const release = spec<Release, ReleaseEdit>()
const RELEASE = {
  summaries: release(
    (r) => textsOf(r.summaries),
    (v) => ({ summaries: trimmed(v) }),
  ),
  remarks: release(
    (r) => textsOf(r.remarks),
    (v) => ({ remarks: trimmed(v) }),
  ),
  // The API gives the title shown: a release without one of its own shows the game's.
  title: release(
    (r) => (r.title === r.work_title ? '' : r.title),
    (v) => ({ title: v.trim() }),
  ),
  platform_id: release(
    (r): string | null => r.platform.id,
    (v) => ({ platform_id: v }),
  ),
  region: release(
    (r): string | null => r.region,
    (v) => ({ region: v as Release['region'] }),
  ),
  edition: release(
    (r) => r.edition,
    (v) => ({ edition: v.trim() }),
  ),
  date: release(
    (r): ReleaseDateValue => ({
      release_precision: r.release_precision,
      release_date: r.release_date,
    }),
    (v) => ({
      release_precision: v.release_precision,
      release_date: v.release_date,
    }),
  ),
  publisher: release(
    (r) => (r.publisher ? terms([r.publisher]) : []),
    (v) => ({ publisher: termRefs(v)[0] ?? null }),
  ),
  release_developers: release(
    (r) => terms(r.release_developers),
    (v) => ({ release_developers: termRefs(v) }),
  ),
  age_rating: release(
    (r) => r.age_rating,
    (v) => ({ age_rating: v.trim() }),
  ),
  players_offline: release(
    (r) => text(r.players_offline),
    (v) => ({ players_offline: count(v) }),
  ),
  players_online: release(
    (r) => text(r.players_online),
    (v) => ({ players_online: count(v) }),
  ),
  product_code: release(
    (r) => r.product_code,
    (v) => ({ product_code: v.trim() }),
  ),
  release_number: release(
    (r) => text(r.release_number),
    (v) => ({ release_number: count(v) }),
  ),
  barcodes: release(
    (r) => r.barcodes,
    (v) => ({ barcodes: v }),
  ),
}

const item = spec<Item, ItemPatch>()
const choice = (value: string | null) => value
const ITEM = {
  remarks: item(
    (i) => textsOf(i.remarks),
    (v) => ({ remarks: trimmed(v) }),
  ),
  title: item(
    (i) => i.title_override,
    (v) => ({ title_override: v.trim() }),
  ),
  format: item(
    (i) => choice(i.format),
    (v) => ({ format: v as Item['format'] }),
  ),
  status: item(
    (i) => choice(i.status),
    (v) => ({ status: v as Item['status'] }),
  ),
  condition: item(
    (i) => choice(i.condition),
    (v) => ({ condition: v as Item['condition'] }),
  ),
  completeness: item(
    (i) => choice(i.completeness),
    (v) => ({ completeness: v as Item['completeness'] }),
  ),
  location_id: item(
    (i) => i.location?.id ?? null,
    (v) => ({ location_id: v }),
  ),
  owner_id: item(
    (i) => i.owner?.id ?? null,
    (v) => ({ owner_id: v }),
  ),
  acquired_on: item(
    (i) => i.acquired_on ?? '',
    (v) => ({ acquired_on: v || null }),
  ),
  purchase_price: item(
    (i) => text(i.purchase_price),
    (v) => ({ purchase_price: amount(v) }),
  ),
  current_value: item(
    (i) => text(i.current_value),
    (v) => ({ current_value: amount(v) }),
  ),
  valued_on: item(
    (i) => i.valued_on ?? '',
    (v) => ({ valued_on: v || null }),
  ),
  sold_on: item(
    (i) => i.sold_on ?? '',
    (v) => ({ sold_on: v || null }),
  ),
  sold_price: item(
    (i) => text(i.sold_price),
    (v) => ({ sold_price: amount(v) }),
  ),
  tags: item(
    (i) => i.tags.join(', '),
    (v) => ({ tags: splitList(v) }),
  ),
  notes: item(
    (i) => i.notes,
    (v) => ({ notes: v }),
  ),
}

export const SPECS = { work: WORK, release: RELEASE, item: ITEM }
type FormOf<T> = { [K in keyof T]: T[K] extends { read: (s: never) => infer V } ? V : never }
export type WorkForm = FormOf<typeof WORK>
export type ReleaseForm = FormOf<typeof RELEASE>
export type ItemForm = FormOf<typeof ITEM>

/** A field's name in the search and the list of changes: "release.edition". */
export interface EditorFieldRef {
  level: FieldLevel
  name: string
}

/** The message key of a field's label. */
const LABELS: Record<FieldLevel, Record<string, string>> = {
  work: {
    title: 'fields.title',
    sort_title: 'fields.sort_title',
    cover: 'fields.cover',
    cover_release_id: 'editor.coverRelease.label',
    variant: 'itemFields.game.variant',
    based_on_id: 'editor.relations.basedOn',
    part_ids: 'editor.relations.parts',
    media_type: 'itemFields.game.kind',
    franchises: 'fields.franchises',
    series: 'fields.series',
    first_release_date: 'itemFields.game.first_release',
    developers: 'fields.developers',
    genres: 'fields.genres',
    game_modes: 'itemFields.game.modes',
    perspectives: 'itemFields.game.perspectives',
    languages: 'itemFields.game.languages',
    play_times: 'works.playTime',
    summaries: 'fields.summary',
    remarks: 'editor.remarks.work',
    videos: 'game.videos.title',
    play_status: 'itemObjects.play',
    rating: 'game.play.rating',
  } satisfies Record<keyof typeof WORK | 'cover' | 'play_status' | 'rating', string>,
  release: {
    title: 'fields.title',
    cover: 'fields.cover',
    platform_id: 'fields.platform',
    region: 'fields.region',
    edition: 'fields.edition',
    date: 'fields.release_date',
    publisher: 'fields.publisher',
    release_developers: 'fields.developers',
    age_rating: 'fields.age_rating',
    players_offline: 'itemFields.release.players_offline',
    players_online: 'itemFields.release.players_online',
    product_code: 'fields.product_code',
    release_number: 'fields.release_number',
    barcodes: 'fields.barcodes',
    summaries: 'fields.summary',
    remarks: 'editor.remarks.release',
  } satisfies Record<keyof typeof RELEASE | 'cover', string>,
  item: {
    title: 'fields.title',
    cover: 'fields.cover',
    format: 'fields.format',
    status: 'fields.status',
    condition: 'fields.condition',
    completeness: 'fields.completeness',
    location_id: 'fields.location',
    owner_id: 'fields.owner',
    acquired_on: 'fields.acquired_on',
    purchase_price: 'fields.purchase_price',
    current_value: 'fields.current_value',
    valued_on: 'itemFields.copy.valued',
    sold_on: 'itemFields.copy.sold',
    sold_price: 'itemFields.copy.sold_price',
    tags: 'fields.tags',
    notes: 'fields.notes',
    remarks: 'editor.remarks.item',
    play_status: 'itemObjects.play',
    rating: 'game.play.rating',
  } satisfies Record<keyof typeof ITEM | 'cover' | 'play_status' | 'rating', string>,
}

export const labelKey = ({ level, name }: EditorFieldRef) => LABELS[level][name] ?? name
/** Every field, from what is shared by most to the single copy. */
export const EDITOR_FIELDS: EditorFieldRef[] = (['work', 'release', 'item'] as const).flatMap(
  (level) => Object.keys(LABELS[level]).map((name) => ({ level, name })),
)

/** How a level's fields are put together on the page: by what they are about. Every field
 * is in exactly one group (labels: editor.groups.<level>.<group>). The basics come first,
 * hold whatever is required and are as high on every level. */
export const GROUPS: Record<FieldLevel, Record<string, string[]>> = {
  work: {
    basics: ['title', 'media_type', 'first_release_date'],
    cover: ['cover', 'cover_release_id'],
    series: ['franchises', 'series', 'developers'],
    relations: ['variant', 'based_on_id', 'part_ids', 'sort_title'],
    play: ['genres', 'game_modes', 'perspectives'],
    languages: ['languages'],
    times: ['play_times'],
    texts: ['summaries', 'remarks', 'videos'],
    own: ['play_status', 'rating'],
  },
  release: {
    basics: ['title', 'platform_id', 'edition'],
    cover: ['cover'],
    date: ['date', 'region', 'publisher', 'release_developers'],
    players: ['players_offline', 'players_online', 'age_rating'],
    numbers: ['product_code', 'release_number', 'barcodes'],
    texts: ['summaries', 'remarks'],
  },
  item: {
    basics: ['title', 'format', 'status'],
    cover: ['cover'],
    state: ['condition', 'completeness'],
    place: ['location_id', 'owner_id'],
    purchase: ['acquired_on', 'purchase_price', 'current_value', 'valued_on'],
    sale: ['sold_on', 'sold_price'],
    notes: ['tags', 'notes', 'remarks'],
    own: ['play_status', 'rating'],
  },
}
/** What can't stay empty (what is said then: editor.required.*). */
const REQUIRED = ['work.title', 'release.platform_id']
export const isRequired = ({ level, name }: EditorFieldRef) => REQUIRED.includes(`${level}.${name}`)
export const groupFields = (level: FieldLevel, group: string) => GROUPS[level][group] ?? []
export const groupOf = ({ level, name }: EditorFieldRef) =>
  Object.keys(GROUPS[level]).find((group) => groupFields(level, group).includes(name)) ?? ''

/** The fixed values of a game, as the catalog keeps them (labels: choices.<choice>.*). */
export const GAME_MODES = [
  'single_player',
  'multiplayer',
  'coop',
  'split_screen',
  'mmo',
  'battle_royale',
]
export const PERSPECTIVES = [
  'first_person',
  'third_person',
  'isometric',
  'side_view',
  'text',
  'auditory',
  'vr',
]
export const LANGUAGES = [
  'ar',
  'zh-Hans',
  'zh-Hant',
  'cs',
  'da',
  'nl',
  'en',
  'en-GB',
  'fi',
  'fr',
  'de',
  'el',
  'he',
  'hu',
  'it',
  'ja',
  'ko',
  'no',
  'pl',
  'pt-BR',
  'pt-PT',
  'ru',
  'es-MX',
  'es-ES',
  'sv',
  'th',
  'tr',
  'uk',
  'vi',
]
