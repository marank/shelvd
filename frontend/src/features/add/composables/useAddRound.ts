import { computed, ref, toValue, watch, type MaybeRefOrGetter, type Ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ApiError } from '@/api/errors'
import type { Platform, Release } from '@/api/types'
import type { Owned } from '@/features/library/composables/useOwned'
import {
  useCreateTracking,
  type TrackingStatus,
} from '@/features/watchlist/composables/useWatchlist'
import { isOut, type Dated, type Precision } from '@/lib/releaseDate'
import { persist, stored } from '@/lib/storage'
import type { AddDestination } from '@/stores/ui'
import { releaseOption, type GameOption } from '../lib/games'
import {
  attachBarcode,
  isRegion,
  lookupBarcode,
  useCreateItem,
  useCreateRelease,
  useImportCandidate,
  type Region,
} from './useAddApi'
import { toItemIn, type ItemDetails } from './useItemDetails'

/** What a draft becomes a copy of: a release of the catalog, a game a source knows, or one
 * entered by hand. The latter two reach the catalog only when the draft is saved. */
type DraftSource =
  | { kind: 'release'; releaseId: string; codeKnown: boolean }
  | { kind: 'import'; provider: string; externalId: string }
  | { kind: 'own' }

/** A game collected, but not saved yet. */
export interface Draft {
  id: string
  title: string
  platform: Platform
  cover: string | null
  code: string
  /** Named by its barcode alone. */
  recognised: boolean
  source: DraftSource
  region: Region
  edition: string
  /** Not out yet, as far as anyone knows. */
  ahead: boolean
  /** '' = see `goesTo`. */
  destination: AddDestination | ''
  /** On Upcoming. */
  status: TrackingStatus
  details: ItemDetails
  /** Why it couldn't be saved. */
  error: string
}

/**
 * The barcode in hand. looking – asking the server; unknown – its game has to be picked;
 * listed – it is in the list already; choose – several releases carry it.
 */
export interface Scanned {
  code: string
  state: 'looking' | 'unknown' | 'listed' | 'choose'
  known: Release[]
}

/** Where saving puts a draft, unless it is set: a game that isn't out yet onto Upcoming –
 * but not one whose box was scanned, and a date nobody knows doesn't make it one. */
export function goesTo(draft: Pick<Draft, 'destination' | 'ahead' | 'code'>): AddDestination {
  return draft.destination || (draft.ahead && !draft.code ? 'track' : 'library')
}

/** The library has a copy of this very release already. */
export const isOwned = ({ source }: Draft, owned?: Owned): boolean =>
  source.kind === 'release' && !!owned?.releases.has(source.releaseId)

const isAhead = (dated: Dated) =>
  dated.release_precision === 'tba' || (!!dated.release_date && !isOut(dated))

const isDrafts = (value: unknown): value is Draft[] =>
  Array.isArray(value) &&
  value.every(
    (d: Partial<Draft> | null) =>
      !!d && !!d.id && !!d.platform?.id && !!d.source?.kind && !!d.details?.format,
  )

/** Games are collected first and saved together. Until then they are kept in this browser
 * (per person and library), so closing the dialog or a reloaded page loses none. */
export function useAddRound(options: {
  libraryId: MaybeRefOrGetter<string>
  userId: MaybeRefOrGetter<string>
  details: Ref<ItemDetails>
  destination: MaybeRefOrGetter<AddDestination | ''>
}) {
  const { t } = useI18n()
  const drafts = ref<Draft[]>([])
  const scanned = ref<Scanned | null>(null)
  const scanError = ref('')
  /** The draft collected last, to say so. */
  const latestId = ref('')
  const latest = computed(() => drafts.value.find((d) => d.id === latestId.value))
  /** The draft being saved. */
  const savingId = ref('')
  const saving = computed(() => !!savingId.value)
  /** Barcodes that couldn't be kept, though their games were saved. */
  const notes = ref<string[]>([])
  const creator = useCreateItem(options.libraryId)
  const importer = useImportCandidate()
  const maker = useCreateRelease()
  const tracker = useCreateTracking()
  let storageKey = ''
  let count = 0
  let lookup = 0

  const message = (e: unknown) => (e instanceof ApiError ? e.message : t('errors.generic'))

  /** The person's list for this library, as it was left. */
  function load() {
    dropCode()
    if (saving.value) return
    notes.value = []
    latestId.value = ''
    // v1: the shape of Draft; a list of another shape isn't read.
    storageKey = `shelvd.add-list.v1.${toValue(options.userId)}.${toValue(options.libraryId)}`
    drafts.value = stored<Draft[]>(storageKey, [], isDrafts)
  }
  watch(drafts, (list) => storageKey && persist(storageKey, list), { deep: true })

  function dropCode() {
    lookup++
    scanned.value = null
    scanError.value = ''
  }

  function collect(
    draft: Pick<Draft, 'title' | 'platform' | 'cover' | 'source' | 'region' | 'edition' | 'ahead'> &
      Partial<Pick<Draft, 'recognised'>>,
  ) {
    drafts.value.unshift({
      recognised: false,
      ...draft,
      id: `${Date.now()}-${count++}`,
      code: scanned.value?.code ?? '',
      // As they are now: what is changed later is for the next games.
      details: { ...options.details.value },
      destination: toValue(options.destination),
      status: 'watching',
      error: '',
    })
    latestId.value = drafts.value[0]?.id ?? ''
    dropCode()
  }

  function add({ title, platform, cover, source }: GameOption, recognised = false) {
    if ('release' in source) {
      const { id, region, edition, barcodes, pending_barcodes } = source.release
      const code = scanned.value?.code ?? ''
      // The barcode named this release itself, or it is among its own.
      const codeKnown =
        scanned.value?.state === 'choose' || [...barcodes, ...pending_barcodes].includes(code)
      collect({
        title,
        platform,
        cover,
        recognised,
        source: { kind: 'release', releaseId: id, codeKnown },
        ahead: isAhead(source.release),
        region,
        edition,
      })
      return
    }
    const { provider, external_id, region, release_date, release_precision } = source.candidate
    collect({
      title,
      platform,
      cover,
      source: { kind: 'import', provider, externalId: external_id },
      ahead: isAhead({
        release_date,
        release_date_end: null,
        release_precision: release_precision as Precision,
      }),
      region: isRegion(region) ? region : 'pal',
      edition: '',
    })
  }

  /** A game no source knows: title and platform are enough. */
  function addOwn(title: string, platform: Platform) {
    collect({
      title,
      platform,
      cover: null,
      source: { kind: 'own' },
      region: 'pal',
      edition: '',
      ahead: false,
    })
  }

  const listed = (code: string) => drafts.value.find((d) => d.code === code)

  /** The barcode in hand is in the list: once more, then. */
  function addAgain() {
    const draft = scanned.value && listed(scanned.value.code)
    if (draft) collect(draft)
  }

  /** A code from the camera, a hand scanner or typed in. Answers whether it still needs
   * its game named. */
  async function scan(raw: string): Promise<boolean> {
    const code = raw.replace(/\s+/g, '')
    if (!code) return false
    dropCode()
    // The server doesn't know a barcode before its draft is saved.
    if (listed(code)) {
      scanned.value = { code, state: 'listed', known: [] }
      return false
    }
    const current = lookup
    scanned.value = { code, state: 'looking', known: [] }
    try {
      const found = await lookupBarcode(code)
      if (current !== lookup) return false
      const [only, ...others] = found.known
      const state = listed(found.code) ? 'listed' : only ? 'choose' : 'unknown'
      scanned.value = { code: found.code, known: found.known, state }
      if (state === 'choose' && only && !others.length) add(releaseOption(only), true)
      return state === 'unknown'
    } catch (e) {
      if (current !== lookup) return false
      // A misread code is of no use; if only the lookup failed, it is still the game's.
      const misread = e instanceof ApiError && e.status === 400
      scanned.value = misread ? null : { code, state: 'unknown', known: [] }
      scanError.value = message(e)
      return !misread
    }
  }

  function remove(id: string) {
    drafts.value = drafts.value.filter((d) => d.id !== id)
  }

  function update(draft: Draft) {
    drafts.value = drafts.value.map((d) => (d.id === draft.id ? { ...draft, error: '' } : d))
  }

  /** The draft's release in the catalog, brought in if need be. */
  async function bringIn(draft: Draft): Promise<string> {
    const { source, title, platform, region, edition, code } = draft
    if (source.kind === 'release') {
      if (code && !source.codeKnown) await keepCode(draft, source.releaseId)
      return source.releaseId
    }
    const release =
      source.kind === 'import'
        ? await importer.mutateAsync({
            provider: source.provider,
            external_id: source.externalId,
            platform_id: platform.id,
            region,
            barcode: null,
          })
        : await maker.mutateAsync({
            title,
            platform_id: platform.id,
            region,
            edition: edition.trim(),
            release_precision: 'day',
            release_date: null,
            release_date_end: null,
            publisher: null,
            series: [],
            franchises: [],
            developers: [],
            genres: [],
            summary: '',
            barcode: null,
          })
    // Trying again doesn't bring it in twice – nor does a second copy entered by hand.
    for (const other of drafts.value) {
      const same =
        other.id === draft.id ||
        (source.kind === 'own' &&
          other.source.kind === 'own' &&
          other.title.toLowerCase() === title.toLowerCase() &&
          other.platform.id === platform.id &&
          other.region === region &&
          other.edition.trim() === edition.trim())
      if (same) other.source = { kind: 'release', releaseId: release.id, codeKnown: false }
    }
    // By itself: a barcode that is taken must not keep the game out.
    if (code) await keepCode(draft, release.id)
    return release.id
  }

  /** The game is saved even if its barcode can't be kept; a note says so. */
  async function keepCode(draft: Draft, releaseId: string) {
    try {
      await attachBarcode(releaseId, draft.code)
    } catch (e) {
      notes.value.push(t('add.barcodeFailed', { title: draft.title, message: message(e) }))
    }
  }

  /** Save what is in the list, one after another. What fails stays there and says why. */
  async function save(): Promise<number> {
    if (saving.value) return 0
    notes.value = []
    const libraryId = toValue(options.libraryId)
    let saved = 0
    // Oldest first, as they were collected.
    for (const id of drafts.value.map((d) => d.id).reverse()) {
      const draft = drafts.value.find((d) => d.id === id)
      if (!draft) continue
      savingId.value = id
      draft.error = ''
      try {
        const releaseId = await bringIn(draft)
        if (goesTo(draft) === 'track')
          await tracker.mutateAsync({
            release_id: releaseId,
            status: draft.status,
            library_id: libraryId || null,
          })
        else await creator.mutateAsync(toItemIn(releaseId, draft.details))
        remove(id)
        saved++
      } catch (e) {
        draft.error = message(e)
      }
    }
    savingId.value = ''
    return saved
  }

  return {
    drafts,
    latest,
    scanned,
    scanError,
    saving,
    savingId,
    notes,
    load,
    add,
    addOwn,
    addAgain,
    scan,
    dropCode,
    remove,
    update,
    save,
  }
}
