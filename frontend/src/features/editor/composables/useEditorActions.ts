import { ArrowRightLeft, CloudDownload, Copy, Merge, Package, Plus, Trash2 } from '@lucide/vue'
import { computed, type Component } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, type RouteLocationRaw } from 'vue-router'
import type { Item, Release } from '@/api/types'
import { useProviders } from '@/features/library/composables/useReference'
import type { DoomedEntry } from '@/features/works/composables/useCopyActions'
import { useAuthStore } from '@/stores/auth'
import { NEW_ITEM } from './blankItem'
import { NEW } from './blankRelease'
import { useEditorLabels } from './useEditorLabels'
import type { Editor } from './useEditor'

export interface EditorAction {
  key: string
  label: string
  icon: Component
  /** A page of its own … */
  to?: RouteLocationRaw
  /** … or something done here. */
  run?: () => unknown
  destructive?: boolean
  /** Why it can't be done right now. */
  blocked?: string
}

type Offered = (EditorAction | false | undefined)[]
interface Groups {
  add?: Offered
  change?: Offered
  remove?: Offered
}

/** What can be done with the chosen game, release or copy besides changing its fields, in
 * groups: adding, moving, removing. Only what the person may do. */
export function useEditorActions(
  editor: Editor,
  ask: {
    duplicateWork: () => void
    mergeWork: () => void
    moveItem: () => void
    moveRelease: () => void
    deleteItem: () => void
    deleteEntry: (entry: DoomedEntry) => void
  },
) {
  const { t } = useI18n()
  const route = useRoute()
  const auth = useAuthStore()
  const providers = useProviders()
  const labels = useEditorLabels()
  const source = computed(() =>
    providers.data.value?.find((p) => p.kind === 'metadata' && p.enabled),
  )

  const query = computed(() => ({ back: route.fullPath }))
  /** What leads to another game would leave the changes behind. */
  const unsaved = computed(() =>
    editor.changes.value.length ? t('editor.actions.saveFirst') : undefined,
  )
  // One of each at a time.
  const mayAddRelease = computed(
    () => auth.isAdmin && !editor.releases.value.some((r) => r.id === NEW),
  )
  const mayAddItem = computed(
    () => editor.mayEditCopies.value && !editor.items.value.some((i) => i.id === NEW_ITEM),
  )

  const deletion = (level: DoomedEntry['level'], id: string, title: string): EditorAction => ({
    key: `delete-${level}`,
    label: t(`works.deleteEntry.${level}`),
    icon: Trash2,
    run: () => ask.deleteEntry({ level, id, title }),
    destructive: true,
  })

  function ofWork(): Groups {
    if (!auth.isAdmin) return {}
    const params = { workId: editor.workId.value }
    return {
      add: [
        {
          key: 'duplicate-work',
          label: t('editor.actions.duplicate.work'),
          icon: Copy,
          run: ask.duplicateWork,
          blocked: unsaved.value,
        },
      ],
      change: [
        source.value && {
          key: 'match-metadata',
          label: t('works.matchData'),
          icon: CloudDownload,
          to: {
            name: 'metadata-match',
            params: { ...params, source: source.value.name },
            query: query.value,
          },
        },
        {
          key: 'merge-work',
          label: t('works.mergeMenu'),
          icon: Merge,
          run: ask.mergeWork,
          blocked: unsaved.value,
        },
      ],
      remove: [deletion('work', params.workId, editor.titleOf('work'))],
    }
  }

  function ofRelease(release: Release): Groups {
    const { id } = release
    if (id === NEW) return {}
    return {
      add: [
        mayAddRelease.value && {
          key: 'duplicate-release',
          label: t('editor.actions.duplicate.release'),
          icon: Copy,
          run: () => editor.startRelease(id),
        },
        mayAddItem.value && {
          key: 'add-item',
          label: t('works.addCopy'),
          icon: Package,
          run: () => editor.startItem(id),
        },
      ],
      change: [
        auth.isAdmin && {
          key: 'move-release',
          label: t('works.moveRelease'),
          icon: ArrowRightLeft,
          run: ask.moveRelease,
          blocked: unsaved.value,
        },
      ],
      remove: [auth.isAdmin && deletion('release', id, labels.release(release))],
    }
  }

  function ofItem({ id, release }: Item): Groups {
    if (id === NEW_ITEM || !editor.mayEditCopies.value) return {}
    return {
      add: [
        mayAddItem.value && {
          key: 'duplicate-item',
          label: t('editor.actions.duplicate.item'),
          icon: Copy,
          run: () => editor.startItem(release.id, id),
        },
      ],
      change: [
        {
          key: 'move-item',
          label: t('works.moveCopy.title'),
          icon: ArrowRightLeft,
          run: ask.moveItem,
        },
      ],
      remove: [
        {
          key: 'delete-copy',
          label: t('works.deleteCopy'),
          icon: Trash2,
          run: ask.deleteItem,
          destructive: true,
        },
      ],
    }
  }

  function ofChosen(): Groups {
    const { level, release, item } = editor
    if (level.value === 'work') return ofWork()
    if (level.value === 'release') return release.value ? ofRelease(release.value) : {}
    return item.value ? ofItem(item.value) : {}
  }

  return computed<EditorAction[][]>(() => {
    const { add = [], change = [], remove = [] } = ofChosen()
    const newRelease = mayAddRelease.value && {
      key: 'new-release',
      label: t('items.release.new'),
      icon: Plus,
      run: () => editor.startRelease(),
    }
    return [[newRelease, ...add], change, remove]
      .map((group) => group.filter((action): action is EditorAction => !!action))
      .filter((group) => group.length)
  })
}
