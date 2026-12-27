/**
 * What the editor can change, and on which of the three levels it sits. Each entry says how
 * a value is read from the API object and what of a patch it becomes; what isn't a plain
 * value (covers are stored at once) is only named, so the search finds it.
 */
import type { Item, ItemPatch, Release, Schemas, Video, Work, WorkPatch } from '@/api/types'
import { splitList } from '@/features/works/composables/form'
import { termRefs, type PickedTerm } from '@/features/works/composables/useTerms'
import type { FieldLevel } from '@/lib/itemFields'
import { textsOf } from '@/lib/texts'

type ReleaseEdit = Omit<Schemas['ReleaseEdit'], 'id'>
export type EditorIn = Schemas['EditorIn']
export type Languages = NonNullable<WorkPatch['languages']>
type ReleaseDateValue = Pick<Release, 'release_precision' | 'release_date' | 'release_date_end'>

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

const work = spec<Work, WorkPatch>()
const WORK = {
  title: work(
    (w) => w.title,
    (v) => ({ title: v.trim() }),
  ),
  franchises: work(
    (w) => terms(w.franchises),
    (v) => ({ franchises: termRefs(v) }),
  ),
  series: work(
    (w) => terms(w.series),
    (v) => ({ series: termRefs(v) }),
  ),
  first_release_date: work(
    (w) => w.first_release_date ?? '',
    (v) => ({ first_release_date: v || null }),
  ),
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
    (v) => ({ summaries: Object.fromEntries(Object.entries(v).map(([k, x]) => [k, x.trim()])) }),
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
      release_date_end: r.release_date_end,
    }),
    (v) => ({
      release_precision: v.release_precision,
      release_date: v.release_date,
      release_date_end: v.release_date_end,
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
    cover: 'fields.cover',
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
    videos: 'game.videos.title',
  } satisfies Record<keyof typeof WORK | 'cover', string>,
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
    tags: 'fields.tags',
    notes: 'fields.notes',
  } satisfies Record<keyof typeof ITEM | 'cover', string>,
}

export const labelKey = ({ level, name }: EditorFieldRef) => LABELS[level][name] ?? name
/** Every field, from what is shared by most to the single copy. */
export const EDITOR_FIELDS: EditorFieldRef[] = (['work', 'release', 'item'] as const).flatMap(
  (level) => Object.keys(LABELS[level]).map((name) => ({ level, name })),
)

/** The values IGDB knows, in its English names (labels: choices.<choice>.*). */
export const GAME_MODES = [
  'Single player',
  'Multiplayer',
  'Co-operative',
  'Split screen',
  'Massively Multiplayer Online (MMO)',
  'Battle Royale',
]
export const PERSPECTIVES = [
  'First person',
  'Third person',
  'Bird view / Isometric',
  'Side view',
  'Text',
  'Auditory',
  'Virtual Reality',
]
export const LANGUAGES = [
  'Arabic',
  'Chinese (Simplified)',
  'Chinese (Traditional)',
  'Czech',
  'Danish',
  'Dutch',
  'English',
  'English (UK)',
  'Finnish',
  'French',
  'German',
  'Greek',
  'Hebrew',
  'Hungarian',
  'Italian',
  'Japanese',
  'Korean',
  'Norwegian',
  'Polish',
  'Portuguese (Brazil)',
  'Portuguese (Portugal)',
  'Russian',
  'Spanish (Mexico)',
  'Spanish (Spain)',
  'Swedish',
  'Thai',
  'Turkish',
  'Ukrainian',
  'Vietnamese',
]
