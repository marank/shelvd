import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, inject, nextTick, provide, reactive, ref, watch, type InjectionKey } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { Item, Release } from '@/api/types'
import { useItemById } from '@/features/items/composables/useItem'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { useWork, useWorkItems } from '@/features/works/composables/useWork'
import type { FieldLevel } from '@/lib/itemFields'
import type { EditorFieldRef } from '../fields'
import { useDrafts } from './useDrafts'

const one = (value: unknown) => (typeof value === 'string' ? value : '')

/**
 * The editor of a game with its releases and the current library's copies. The address names
 * the chosen branch (`?release=`, `?item=`). Who may change the catalog entry sees the levels;
 * everybody else edits their copy and only reads the rest (`simple`).
 */
function createEditor() {
  const route = useRoute()
  const router = useRouter()
  const client = useQueryClient()
  const workId = computed(() => one(route.params.workId))
  const wantedItem = computed(() => one(route.query.item))
  const wantedRelease = computed(() => one(route.query.release))

  // A copy knows its library, which becomes the current one.
  const lookup = useItemById(wantedItem)
  const current = useCurrentLibrary()
  const libraryId = computed(() => lookup.libraryId.value || current.id.value)
  const library = useLibrary(libraryId)
  const work = useWork(workId)
  const copies = useWorkItems(libraryId, workId)
  const releases = computed<Release[]>(() => work.data.value?.releases ?? [])
  const items = computed<Item[]>(() => copies.data.value?.items ?? [])

  const simple = computed(
    () => !work.data.value?.can_edit && !releases.value.some((r) => r.can_edit),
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
  const level = computed<FieldLevel>(() =>
    item.value ? 'item' : release.value ? 'release' : 'work',
  )

  const mayEditCopies = computed(() => canEdit(library.data.value?.role))
  const can = computed<Record<FieldLevel, boolean>>(() => ({
    work: !!work.data.value?.can_edit,
    release: !!release.value?.can_edit,
    item: !!item.value && mayEditCopies.value,
  }))
  const lookingUp = computed(
    () => !!wantedItem.value && !lookup.libraryId.value && !lookup.isError.value,
  )
  const ready = computed(() => {
    if (!work.data.value || lookingUp.value) return false
    if (!libraryId.value) return !current.libraries.isPending.value
    return !copies.isPending.value && !library.isPending.value
  })
  const allowed = computed(() => !simple.value || can.value.item)

  const drafts = useDrafts(work.data, releases, items)
  const ids = computed<Record<FieldLevel, string>>(() => ({
    work: workId.value,
    release: release.value?.id ?? '',
    item: item.value?.id ?? '',
  }))

  // The chosen level is open, those above it folded in until somebody wants them.
  const open = reactive<Record<FieldLevel, boolean>>({ work: false, release: false, item: false })
  // Not before everything is there: a copy that is still loading would open the game.
  watch(
    () => ready.value && `${level.value}:${ids.value[level.value]}`,
    (chosen) => chosen && (open[level.value] = true),
    { immediate: true },
  )

  const branch = (to: { release?: string; item?: string }) => {
    const { release: _r, item: _i, ...rest } = route.query
    return { name: 'editor', params: { workId: workId.value }, query: { ...rest, ...to } }
  }

  /** Where the search found a field: the branch to take there; none = nothing to edit. */
  function branchFor(wanted: FieldLevel) {
    if (ids.value[wanted] || wanted === 'work') return {}
    if (wanted === 'release') return releases.value[0] && { release: releases.value[0].id }
    const copy = items.value.find((i) => i.release.id === release.value?.id) ?? items.value[0]
    return copy && { item: copy.id }
  }
  const found = ref('')
  async function goTo(field: EditorFieldRef) {
    const target = branchFor(field.level)
    if (!target) return
    if (Object.keys(target).length) await router.replace(branch(target))
    open[field.level] = true
    await nextTick()
    found.value = `${field.level}.${field.name}`
    const root = document.querySelector<HTMLElement>(`[data-edit="${found.value}"]`)
    root?.scrollIntoView({ block: 'center' })
    root
      ?.querySelector<HTMLElement>(
        '[data-control] :is(input:not([type=file]), select, textarea, button)',
      )
      ?.focus()
  }

  const save = useMutation({
    mutationFn: () =>
      unwrap(
        api.PATCH('/api/editor/{work_id}', {
          params: { path: { work_id: workId.value } },
          body: drafts.body.value,
        }),
      ),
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
    ids,
    open,
    branch,
    branchFor,
    goTo,
    found,
    save,
    ...drafts,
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
