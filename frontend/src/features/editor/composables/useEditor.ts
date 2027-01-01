import { useMediaQuery } from '@vueuse/core'
import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, inject, nextTick, provide, reactive, ref, watch, type InjectionKey } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter, type LocationQueryRaw } from 'vue-router'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { Item, Release } from '@/api/types'
import { useItemById } from '@/features/items/composables/useItem'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { usePlatforms } from '@/features/library/composables/useReference'
import { useWork, useWorkItems } from '@/features/works/composables/useWork'
import { coverFrame, type CoverFrame } from '@/lib/coverFrame'
import type { FieldLevel } from '@/lib/itemFields'
import { useAuthStore } from '@/stores/auth'
import { groupFields, groupOf, labelKey, type EditorFieldRef, type EditorIn } from '../fields'
import { blankItem, NEW_ITEM } from './blankItem'
import { blankRelease, NEW } from './blankRelease'
import { useCoverDraft } from './useCoverDraft'
import { useDrafts, type Change } from './useDrafts'
import { OWN, usePlayDraft } from './usePlayDraft'

/** What is changed of a level's entry, or of what the person says for themselves. */
export type EditorChange = Omit<Change, 'level'> & { level: FieldLevel | 'own' }

/** The cover an entry shows: its own, or what is there instead. */
interface ShownCover {
  src: string | null
  aspect: number | null
  own: boolean
  frame: CoverFrame | null
}

const one = (value: unknown) => (typeof value === 'string' ? value : '')

/**
 * The editor of a game with its releases and the current library's copies. The address names
 * the chosen branch (`?release=`, `?item=`) and, where it isn't the branch's own, the level
 * that is edited (`?level=`: the game above a copy). Who may change the catalog entry sees the levels;
 * everybody else edits their copy and only reads the rest (`simple`).
 */
function createEditor() {
  const route = useRoute()
  const router = useRouter()
  const client = useQueryClient()
  const { t } = useI18n()
  const auth = useAuthStore()
  const platforms = usePlatforms()
  const workId = computed(() => one(route.params.workId))
  const wantedItem = computed(() => one(route.query.item))
  const wantedRelease = computed(() => one(route.query.release))

  /** The copy that turned out to be the release being added (`?release=new&move=`): it moves
   * there when that is saved. */
  const moving = computed(() =>
    wantedRelease.value === NEW || drafts.touched(NEW) ? one(route.query.move) : '',
  )
  // A copy knows its library, which becomes the current one.
  const sought = computed(() =>
    wantedItem.value && wantedItem.value !== NEW_ITEM ? wantedItem.value : one(route.query.move),
  )
  const lookup = useItemById(sought)
  const current = useCurrentLibrary()
  const libraryId = computed(() => lookup.libraryId.value || current.id.value)
  const library = useLibrary(libraryId)
  const work = useWork(workId)
  const copies = useWorkItems(libraryId, workId)
  const known = computed<Release[]>(() => work.data.value?.releases ?? [])
  // One being added (`?release=new`) is a release like the others, only empty; it stays while
  // something was entered.
  const blank = computed<Release[]>(() =>
    work.data.value && auth.canContribute && (wantedRelease.value === NEW || drafts.touched(NEW))
      ? [blankRelease(work.data.value, t('items.release.new'))]
      : [],
  )
  /** With what makes it recognisable: a new one's is only entered here. */
  const releases = computed<Release[]>(() => [
    ...known.value,
    ...blank.value.map((release) => {
      const { platform_id, region, edition } = drafts.releaseForm(NEW)
      const platform = platforms.data.value?.find((p) => p.id === platform_id)
      return {
        ...release,
        platform: platform ?? release.platform,
        region: region as Release['region'],
        edition,
      }
    }),
  ])
  /** The release a copy is being added to (`?item=new-item`), until it is saved or dropped. */
  const addingTo = ref(wantedItem.value === NEW_ITEM ? wantedRelease.value : '')
  const items = computed<Item[]>(() => {
    const to = mayEditCopies.value && known.value.find((r) => r.id === addingTo.value)
    return [...(copies.data.value?.items ?? []), ...(to ? [blankItem(to, libraryId.value)] : [])]
  })

  const simple = computed(
    () => !work.data.value?.can_edit && ![...known.value, ...blank.value].some((r) => r.can_edit),
  )
  const item = computed<Item | undefined>(
    () =>
      items.value.find((i) => i.id === wantedItem.value) ??
      (simple.value
        ? (items.value.find((i) => i.release.id === wantedRelease.value) ?? items.value[0])
        : undefined),
  )
  const release = computed<Release | undefined>(() => {
    const id = item.value?.release.id ?? wantedRelease.value
    return releases.value.find((r) => r.id === id)
  })
  const mayEditCopies = computed(() => canEdit(library.data.value?.role))
  const can = computed<Record<FieldLevel, boolean>>(() => ({
    work: !!work.data.value?.can_edit,
    release: !!release.value?.can_edit,
    item: !!item.value && mayEditCopies.value,
  }))
  /** Whose turn it is: the level asked for, else that of what was opened. */
  const level = computed<FieldLevel>(() => {
    const wanted = one(route.query.level)
    if (simple.value) return 'item'
    if (wanted === 'work' || (wanted === 'release' && release.value)) return wanted
    if (can.value.item) return 'item'
    return release.value ? 'release' : 'work'
  })
  // Another copy of the same game is there already.
  const lookingUp = computed(
    () =>
      !!sought.value &&
      !lookup.libraryId.value &&
      !lookup.isError.value &&
      !items.value.some((i) => i.id === sought.value),
  )
  const ready = computed(() => {
    if (!work.data.value || lookingUp.value || play.pending.value) return false
    if (!libraryId.value) return !current.libraries.isPending.value
    return !copies.isPending.value && !library.isPending.value
  })
  const allowed = computed(() => !simple.value || can.value.item)

  const covers = useCoverDraft()
  const drafts = useDrafts(
    work.data,
    computed(() => [...known.value, ...blank.value]),
    items,
    covers,
  )
  const play = usePlayDraft(workId)
  const changes = computed<EditorChange[]>(() => [
    ...drafts.changes.value,
    ...(play.fields.value.length
      ? [{ level: 'own' as const, id: 'own', fields: play.fields.value }]
      : []),
  ])
  /** The platform a play status is about: the copy's; at the game it's all of them. */
  const platformOf = (id: string) => items.value.find((i) => i.id === id)?.release.platform.id
  function changed(id: string, name?: string): boolean {
    if (name === undefined)
      return drafts.changed(id) || ownOf(id).some((field) => changed(id, field))
    return OWN.includes(name) ? play.changed(name, platformOf(id)) : drafts.changed(id, name)
  }
  /** A copy shows a changed play status as its own; the rating is the game's. */
  const ownOf = (id: string) =>
    id === workId.value ? ['rating'] : platformOf(id) ? ['play_status'] : []
  function undo(id: string, name: string) {
    if (OWN.includes(name)) play.undo(name, platformOf(id))
    else drafts.undo(id, name)
  }
  /** The copy whose new release was filled in. */
  let begun = ''
  function discard() {
    begun = ''
    addingTo.value = ''
    drafts.discard()
    play.discard()
  }
  const ids = computed<Record<FieldLevel, string>>(() => ({
    work: workId.value,
    release: release.value?.id ?? '',
    item: item.value?.id ?? '',
  }))

  // With room every group starts open, on phones only the basics – until somebody folds it.
  const roomy = useMediaQuery('(min-width: 1024px)')
  const folds = reactive(new Map<string, boolean>())
  // Basics and cover are on every level and fold on all of them at once, so nothing jumps.
  const foldKey = (of: FieldLevel, group: string) =>
    group === 'basics' || group === 'cover' ? group : `${of}.${group}`
  const isOpen = (of: FieldLevel, group: string) =>
    folds.get(foldKey(of, group)) ?? (roomy.value || group === 'basics')
  const toggle = (of: FieldLevel, group: string, open = !isOpen(of, group)) =>
    void folds.set(foldKey(of, group), open)
  const groupChanged = (of: FieldLevel, group: string) =>
    groupFields(of, group).some((name) => changed(ids.value[of], name))

  /** What kind of thing the game is; a platform is called and offered accordingly. */
  const kind = computed(() =>
    work.data.value ? (drafts.workForm(workId.value).media_type ?? 'game') : 'game',
  )
  const ofKind = (field: EditorFieldRef) =>
    field.level === 'release' && field.name === 'platform_id'
  const labelOf = (field: EditorFieldRef) =>
    t(ofKind(field) ? `editor.platform.${kind.value}.label` : labelKey(field))
  const hintOf = (field: EditorFieldRef) =>
    t(
      ofKind(field)
        ? `editor.platform.${kind.value}.hint`
        : `editor.hints.${field.level}.${field.name}`,
    )
  /** The platforms for this kind of thing, and the chosen one whatever it is. */
  const platformsFor = (chosen: string | null) =>
    (platforms.data.value ?? []).filter((p) => p.media_type === kind.value || p.id === chosen)
  // Where there is just one, a new release is for that one.
  const only = computed(() => {
    const fitting = platformsFor(null)
    return blank.value.length && fitting.length === 1 ? fitting[0]!.id : ''
  })
  watch(
    only,
    (id) => {
      const form = drafts.releaseForm(NEW)
      if (id && !form.platform_id) form.platform_id = id
    },
    { immediate: true },
  )

  /** The address of a level, or of a release or copy; the levels above and below stay. */
  function branch(to: { release?: string; item?: string; level?: FieldLevel }) {
    const { level: _l, release: r, item: i, ...rest } = route.query
    const query: LocationQueryRaw = {
      ...rest,
      ...(to.release || to.item ? {} : { ...(r ? { release: r } : {}), ...(i ? { item: i } : {}) }),
      ...to,
    }
    // The copy that moves is opened: it did, or it stays where it was.
    if (to.item && to.item === query.move) delete query.move
    if (query.level === (query.item ? 'item' : query.release ? 'release' : 'work'))
      delete query.level
    return { name: 'editor', params: { workId: workId.value }, query }
  }

  /** How to get to a level: the branch to take; none = nothing to edit there. */
  function branchFor(wanted: FieldLevel) {
    if (wanted === 'item') {
      if (!mayEditCopies.value) return undefined
      const copy =
        item.value ?? items.value.find((i) => i.release.id === release.value?.id) ?? items.value[0]
      return copy && { item: copy.id }
    }
    if (wanted === 'work' || release.value) return { level: wanted }
    return known.value[0] && { release: known.value[0].id }
  }
  const found = ref('')
  async function goTo(field: EditorFieldRef) {
    const target = branchFor(field.level)
    if (!target) return
    await router.replace(branch(target))
    toggle(field.level, groupOf(field), true)
    found.value = `${field.level}.${field.name}`
    const find = () => document.querySelector<HTMLElement>(`[data-edit="${found.value}"]`)
    await nextTick()
    // A group that was folded in takes a few steps to bring its fields.
    for (let step = 0; step < 20 && !find(); step++) await new Promise((done) => setTimeout(done))
    const root = find()
    root
      ?.querySelector<HTMLElement>(
        '[data-control] :is(input:not([type=file]), select, textarea, button)',
      )
      ?.focus({ preventScroll: true })
    // Where it ends up is known once the group is unfolded.
    const folding = root?.closest('[data-slot="collapsible-content"]')?.getAnimations() ?? []
    await Promise.allSettled(folding.map((animation) => animation.finished))
    root?.scrollIntoView({ block: 'center' })
  }

  // Title and cover sit on every level; the lowest that has one of its own is shown.
  function ownTitle(of: FieldLevel) {
    const id = ids.value[of]
    if (!id) return ''
    const form = { work: drafts.workForm, release: drafts.releaseForm, item: drafts.itemForm }[of]
    return form(id).title.trim()
  }
  const titleOf = (of: FieldLevel) =>
    (of === 'item' && ownTitle('item')) ||
    (of !== 'work' && ownTitle('release')) ||
    ownTitle('work')
  // Covers as they will be once saved: a changed one counts for the levels below it too.
  const picture = (
    src: string | null = null,
    aspect: number | null = null,
    own = false,
  ): ShownCover => ({ src, aspect, own, frame: null })
  /** An entry's own cover: the new one, else the stored one unless that is to go. */
  function ownPicture(id: string, stored: boolean, of: Pick<Item, 'cover_url' | 'cover_aspect'>) {
    const draft = covers.of(id)
    if (draft) return picture(draft.url, null, true)
    return stored && draft === undefined ? picture(of.cover_url, of.cover_aspect, true) : undefined
  }
  const ofRelease = (r: Release) => ownPicture(r.id, !!r.cover_url && !r.cover_from_game, r)
  function gameCover(): ShownCover {
    const game = work.data.value!
    const own = ownPicture(game.id, game.has_cover, game)
    if (own) return own
    // Without one it shows the chosen release's, else its earliest (Work.shown_cover).
    const chosen = drafts.workForm(game.id).cover_release_id
    const [first] = [...known.value]
      .sort(
        (a, b) =>
          Number(b.id === chosen) - Number(a.id === chosen) ||
          a.sort_date.localeCompare(b.sort_date),
      )
      .flatMap((r) => ofRelease(r) ?? [])
    return { ...(first ?? picture()), own: false }
  }
  function releaseCover(r: Release): ShownCover {
    const own = ofRelease(r)
    if (own) return own
    const game = gameCover()
    if (!game.own) return picture()
    return { ...game, own: false, frame: coverFrame({ ...r, cover_from_game: true }) }
  }
  function coverOf(of: FieldLevel): ShownCover {
    const copy = item.value
    if (of === 'work') return gameCover()
    if (of === 'item' && copy) {
      const own = ownPicture(copy.id, copy.has_cover_override, copy)
      const box = releases.value.find((r) => r.id === copy.release.id) ?? copy.release
      return own ?? { ...releaseCover(box), own: false }
    }
    return release.value ? releaseCover(release.value) : picture()
  }
  const ownCover = (of: FieldLevel) => !!work.data.value && coverOf(of).own
  /** Back to what the level above has; one that was only chosen here is just dropped. */
  function removeCover(of: FieldLevel) {
    const id = ids.value[of]
    covers.drop(id)
    if (coverOf(of).own) covers.remove(id)
  }

  /** The first required field that was left empty. */
  const missing = computed<EditorFieldRef | undefined>(() => {
    if (drafts.changed(workId.value, 'title') && !ownTitle('work'))
      return { level: 'work', name: 'title' }
    if (drafts.changed(NEW) && !drafts.releaseForm(NEW).platform_id)
      return { level: 'release', name: 'platform_id' }
    return undefined
  })
  /** Opens an empty release or copy – or one that starts out like another. */
  async function startRelease(like?: string, move?: string) {
    const to = branch({ release: NEW })
    if (move) to.query.move = move
    await router.replace(to)
    // What is on one box only stays there.
    if (like) drafts.copyFrom('release', like, NEW, ['barcodes', 'product_code'])
  }
  // For a copy it starts as the release the copy had: only what differs needs changing.
  const movingFrom = computed(() =>
    ready.value && wantedRelease.value === NEW
      ? (items.value.find((i) => i.id === moving.value)?.release.id ?? '')
      : '',
  )
  watch(
    movingFrom,
    (id) => {
      // Once: coming back to it finds what was entered since.
      if (!id || begun === moving.value) return
      begun = moving.value
      drafts.copyFrom('release', id, NEW, ['barcodes', 'product_code'])
    },
    { immediate: true },
  )
  /** The release there is already that a copy's new one describes. */
  const sameRelease = computed(() => {
    if (!moving.value) return undefined
    const like = (
      r: Pick<Release, 'region' | 'edition' | 'release_date' | 'release_precision'>,
      platform: string | null,
    ) =>
      [
        platform,
        r.region,
        r.edition.trim().toLowerCase(),
        r.release_precision,
        r.release_date,
      ].join('|')
    const { platform_id, region, edition, date } = drafts.releaseForm(NEW)
    const wanted = like({ region: region as Release['region'], edition, ...date }, platform_id)
    return known.value.find((r) => like(r, r.platform.id) === wanted)
  })
  async function startItem(releaseId: string, like?: string) {
    addingTo.value = releaseId
    await router.replace(branch({ release: releaseId, item: NEW_ITEM }))
    if (like) drafts.copyFrom('item', like, NEW_ITEM)
  }
  /** Drops every change; a new release or copy goes altogether. */
  async function reset() {
    if (wantedItem.value === NEW_ITEM)
      await router.replace(
        simple.value && copies.data.value?.items[0]
          ? branch({ item: copies.data.value.items[0].id })
          : branch({ release: addingTo.value }),
      )
    if (moving.value) await router.replace(branch({ item: moving.value }))
    else if (wantedRelease.value === NEW) {
      const { release: _r, level: _l, ...query } = route.query
      await router.replace({ name: 'editor', params: { workId: workId.value }, query })
    }
    discard()
  }

  const save = useMutation({
    mutationFn: () => {
      const params = { path: { work_id: workId.value } }
      const body: EditorIn = {
        ...drafts.body.value,
        new_releases: drafts.body.value.new_releases!.map((release) => ({
          ...release,
          item_ids: moving.value ? [moving.value] : [],
        })),
        own: play.body.value,
      }
      const files = drafts.files()
      if (!files.length) return unwrap(api.PATCH('/api/editor/{work_id}', { params, body }))
      return unwrap(
        api.POST('/api/editor/{work_id}', {
          params,
          body: { payload: body, files: [] },
          bodySerializer: () => {
            const form = new FormData()
            form.append('payload', JSON.stringify(body))
            for (const { name, file } of files) form.append('files', file, name)
            return form
          },
        }),
      )
    },
    // Lists, trees, pages of companies …: anything may show what was changed.
    onSuccess: () => client.invalidateQueries(),
  })

  return {
    workId,
    libraryId,
    library: library.data,
    work: work.data,
    isError: work.isError,
    releases,
    items,
    release,
    item,
    level,
    simple,
    can,
    ready,
    allowed,
    mayEditCopies,
    moving,
    sameRelease,
    startRelease,
    startItem,
    ids,
    isOpen,
    toggle,
    groupChanged,
    ownTitle,
    ownCover,
    hasCover: (r: Release) => !!ofRelease(r),
    coverOf,
    covers,
    removeCover,
    titleOf,
    branch,
    branchFor,
    goTo,
    found,
    kind,
    labelOf,
    hintOf,
    platformsFor,
    missing,
    reset,
    save,
    ...drafts,
    play,
    changes,
    changed,
    undo,
    discard,
  }
}

export type Editor = ReturnType<typeof createEditor>
const EDITOR: InjectionKey<Editor> = Symbol('editor')

export function provideEditor(): Editor {
  const editor = createEditor()
  provide(EDITOR, editor)
  return editor
}
/** The editor a component is part of. */
export const useEditor = () => inject(EDITOR)!
