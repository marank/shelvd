<script setup lang="ts">
// The one editor for a game, its releases and its copies. Admins choose in
// a tree which of them they change; who only keeps copies edits theirs and reads the rest.
import { useEventListener } from '@vueuse/core'
import { ArrowLeft, Disc3 } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { onBeforeRouteLeave, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'
import { toast } from 'vue-sonner'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import GameSection from '@/features/game/components/GameSection.vue'
import ForbiddenView from '@/features/library/views/ForbiddenView.vue'
import DeleteCopyDialog from '@/features/works/components/DeleteCopyDialog.vue'
import DeleteEntryDialog from '@/features/works/components/DeleteEntryDialog.vue'
import MoveCopyDialog from '@/features/works/components/MoveCopyDialog.vue'
import MergeWorkDialog from '@/features/works/components/MergeWorkDialog.vue'
import MoveReleaseDialog from '@/features/works/components/MoveReleaseDialog.vue'
import type { DoomedEntry } from '@/features/works/composables/useCopyActions'
import { useDuplicateWork } from '@/features/works/composables/useWork'
import { editorPage } from '@/lib/editor'
import type { Item, Release, Work } from '@/api/types'
import { useAuthStore } from '@/stores/auth'
import { backTarget } from '@/features/works/composables/form'
import type { ItemFieldKey } from '@/lib/itemFields'
import EditorActions from '../components/EditorActions.vue'
import EditorActionsMenu from '../components/EditorActionsMenu.vue'
import EditorBar from '../components/EditorBar.vue'
import EditorNav from '../components/EditorNav.vue'
import EditorPanel from '../components/EditorPanel.vue'
import ItemFields from '../components/ItemFields.vue'
import LockedFacts from '../components/LockedFacts.vue'
import ReleaseFields from '../components/ReleaseFields.vue'
import WorkFields from '../components/WorkFields.vue'
import { NEW_ITEM } from '../composables/blankItem'
import { NEW } from '../composables/blankRelease'
import { provideEditor } from '../composables/useEditor'
import { useEditorActions } from '../composables/useEditorActions'
import { useEditorLabels } from '../composables/useEditorLabels'

const WORK_FACTS: ItemFieldKey[] = [
  'game.franchises',
  'game.series',
  'game.developers',
  'game.genres',
  'game.first_release',
  'game.modes',
  'game.perspectives',
]
const RELEASE_FACTS: ItemFieldKey[] = [
  'platform.name',
  'release.region',
  'release.edition',
  'release.date',
  'publisher.name',
  'release.age_rating',
  'release.product_code',
]

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const editor = provideEditor()
const { work, release, item, can, simple, level, ready, allowed, changes, library } = editor
const labels = useEditorLabels()
const auth = useAuthStore()

// Another level or entry starts at its top, not where the last one was scrolled to.
const panel = ref<HTMLElement | null>(null)
watch(
  () => editor.ids.value[level.value],
  async () => {
    await nextTick()
    if (panel.value && panel.value.getBoundingClientRect().top < 0)
      panel.value.scrollIntoView({ block: 'start' })
  },
)
const back = computed<RouteLocationRaw>(() => {
  if (route.query.back) return backTarget(route.query.back)
  if (item.value && item.value.id !== NEW_ITEM)
    return { name: 'item', params: { itemId: item.value.id } }
  if (editor.moving.value) return { name: 'item', params: { itemId: editor.moving.value } }
  if (release.value && release.value.id !== NEW)
    return { name: 'release', params: { releaseId: release.value.id } }
  return { name: 'work', params: { workId: editor.workId.value } }
})
/** As a step back in the history where that leads there: a list is then where it was left. */
function goBack(to = back.value) {
  const { fullPath } = router.resolve(to)
  if (router.options.history.state.back === fullPath) router.back()
  else void router.push(to)
}
const showTree = computed(() => !simple.value || (can.value.item && editor.items.value.length > 1))

const catalogOpen = ref(true)

/** What has to be filled in or changed first, shown where that is done. */
async function refused() {
  const missing = editor.missing.value
  if (!missing && !editor.sameRelease.value) return false
  toast.error(
    missing
      ? t('editor.required.missing', { field: editor.labelOf(missing) })
      : t('works.moveCopy.same'),
  )
  if (missing?.level !== 'work' && release.value?.id !== NEW)
    await router.replace(editor.branch({ release: NEW }))
  if (missing) await editor.goTo(missing)
  return true
}
async function save() {
  if (!changes.value.length || editor.save.isPending.value || (await refused())) return
  const target = back.value
  const moving = editor.moving.value
  let added: { release?: string; item?: string }
  try {
    const saved = await editor.save.mutateAsync()
    added = { release: saved.added[0], item: saved.added_items[0] ?? (saved.added[0] && moving) }
  } catch {
    return // shown in the bar
  }
  toast.success(t('items.saved'))
  // What was added stays open: now it can take a cover.
  if (added.item) await router.replace(editor.branch({ item: added.item }))
  else if (added.release) await router.replace(editor.branch({ release: added.release }))
  editor.discard()
  if (!added.item && !added.release) goBack(target)
}

const removing = ref<Item | null>(null)
function deleted(copy: Item) {
  const other = editor.items.value.find((i) => i.id !== copy.id)
  if (!simple.value) void router.replace(editor.branch({ release: copy.release.id }))
  else if (other) void router.replace(editor.branch({ item: other.id }))
  else void router.push({ name: 'work', params: { workId: editor.workId.value } })
}
const relocating = ref<Item | null>(null)
const relocatingRelease = ref<Release | null>(null)
const merging = ref<Work | null>(null)
const doomed = ref<DoomedEntry | null>(null)
async function leaveDeleted({ level: of }: DoomedEntry) {
  if (of === 'work') {
    editor.discard()
    return router.push('/')
  }
  const query = { ...route.query, release: undefined, item: undefined, level: undefined }
  return router.replace({ name: 'editor', params: { workId: editor.workId.value }, query })
}
const duplicating = ref(false)
const duplicate = useDuplicateWork()
async function duplicateWork() {
  const copy = await duplicate.mutateAsync(editor.workId.value)
  duplicating.value = false
  toast.success(t('editor.actions.duplicated', { title: copy.title }))
  void router.push(editorPage({ workId: copy.id }))
}
const actions = useEditorActions(editor, {
  duplicateWork: () => (duplicating.value = true),
  mergeWork: () => (merging.value = editor.work.value ?? null),
  moveRelease: () => (relocatingRelease.value = release.value ?? null),
  moveItem: () => (relocating.value = item.value ?? null),
  deleteEntry: (entry) => (doomed.value = entry),
  deleteItem: () => (removing.value = item.value ?? null),
})

// Leaving with unsaved changes asks first; another branch of the same game keeps them.
const leaving = ref<string | null>(null)
onBeforeRouteLeave((to) => {
  if (!changes.value.length) return true
  leaving.value = to.fullPath
  return false
})
const asking = computed({
  get: () => leaving.value !== null,
  set: (open) => {
    if (!open) leaving.value = null
  },
})
function leave() {
  const to = leaving.value!
  editor.discard()
  leaving.value = null
  void router.push(to)
}
useEventListener(window, 'beforeunload', (event) => {
  if (changes.value.length) event.preventDefault()
})
</script>

<template>
  <p
    v-if="editor.isError.value"
    class="p-6 text-sm text-muted-foreground"
    data-testid="editor-gone"
  >
    {{ t('editor.gone') }}
  </p>
  <div v-else-if="!ready" class="grid flex-1 place-items-center"><Spinner class="size-6" /></div>
  <ForbiddenView v-else-if="!allowed" />
  <form
    v-else-if="work"
    class="flex flex-1 flex-col [--fold:0.12s]"
    novalidate
    data-testid="editor"
    @submit.prevent="save"
  >
    <header class="flex flex-wrap items-end gap-x-6 gap-y-3 border-b px-4 py-3 md:px-6">
      <div class="min-w-0 flex-1 basis-60">
        <a
          :href="router.resolve(back).href"
          class="mb-1 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
          data-testid="edit-back"
          @click.exact.prevent="goBack()"
        >
          <ArrowLeft class="size-3.5" /> {{ t('actions.back') }}
        </a>
        <h1 class="text-lg font-semibold tracking-tight break-words">
          {{ simple && item ? item.title : work.title }}
        </h1>
        <p class="text-sm text-muted-foreground">
          {{ simple ? t('items.editCopy') : t('actions.edit') }}
        </p>
      </div>
    </header>

    <div class="@container/editor flex-1">
      <div
        class="grid max-w-[100rem] grid-cols-1 items-start gap-4 px-4 py-4 md:px-6 lg:gap-6"
        :class="
          showTree
            ? 'lg:grid-cols-[24rem_minmax(0,1fr)] @min-[78rem]/editor:grid-cols-[24rem_minmax(0,1fr)_12rem]'
            : '@min-[78rem]/editor:grid-cols-[minmax(0,56rem)_12rem]'
        "
      >
        <EditorNav v-if="showTree" />
        <div ref="panel" class="min-w-0 scroll-mt-16 space-y-4" :class="!showTree && 'max-w-4xl'">
          <EditorPanel
            v-if="level === 'work'"
            level="work"
            :title="work.title"
            :detail="labels.releases(work.releases)"
            :reach="t('editor.reach.catalog')"
            :locked="!can.work"
          >
            <WorkFields v-if="can.work" />
            <LockedFacts
              v-else-if="work.releases[0]"
              :release="work.releases[0]"
              :fields="WORK_FACTS"
            />
            <template v-if="actions.length" #actions>
              <div class="@min-[78rem]/editor:hidden"><EditorActionsMenu :groups="actions" /></div>
            </template>
          </EditorPanel>

          <EditorPanel
            v-else-if="level === 'release' && release"
            level="release"
            :title="release.platform.name"
            :platform="release.platform"
            :detail="labels.box(release)"
            :reach="t('editor.reach.catalog')"
            :locked="!can.release"
          >
            <p
              v-if="release.id === NEW && editor.moving.value"
              class="rounded-md bg-primary/10 px-3 py-2 text-sm"
              data-testid="moving-hint"
            >
              {{ t('works.moveCopy.newHint') }}
              <template v-if="!auth.isAdmin">{{ t('works.moveCopy.review') }}</template>
            </p>
            <ReleaseFields v-if="can.release" :key="release.id" />
            <LockedFacts v-else :release="release" :fields="RELEASE_FACTS" />
            <template v-if="actions.length" #actions>
              <div class="@min-[78rem]/editor:hidden"><EditorActionsMenu :groups="actions" /></div>
            </template>
          </EditorPanel>

          <EditorPanel
            v-else-if="item"
            level="item"
            :title="item.release.platform.name"
            :platform="item.release.platform"
            :detail="labels.boxOfCopy(item)"
            :reach="t('editor.reach.library', { library: library?.name ?? '' })"
          >
            <ItemFields :key="item.id" />
            <template v-if="actions.length" #actions>
              <div class="@min-[78rem]/editor:hidden"><EditorActionsMenu :groups="actions" /></div>
            </template>
          </EditorPanel>

          <GameSection
            v-if="simple && item"
            v-model:open="catalogOpen"
            class="@container"
            :title="t('editor.catalog.title')"
            testid="editor-catalog"
          >
            <p class="mb-4 text-xs text-muted-foreground">{{ t('editor.catalog.hint') }}</p>
            <LockedFacts :release="item.release" :fields="[...RELEASE_FACTS, ...WORK_FACTS]" />
            <div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2 border-t pt-3">
              <p class="text-sm">{{ t('editor.catalog.differs') }}</p>
              <Button
                type="button"
                size="sm"
                variant="outline"
                data-testid="other-release"
                @click="relocating = item"
              >
                <Disc3 class="size-4" /> {{ t('editor.catalog.choose') }}
              </Button>
            </div>
          </GameSection>
        </div>
        <EditorActions
          v-if="actions.length"
          :groups="actions"
          class="sticky top-4 hidden @min-[78rem]/editor:block"
        />
      </div>
    </div>
    <EditorBar />
    <ConfirmDialog
      v-model:open="asking"
      :title="t('editor.leave.title')"
      :description="t('editor.leave.hint')"
      :confirm-label="t('editor.discard')"
      @confirm="leave"
    />
    <ConfirmDialog
      v-model:open="duplicating"
      harmless
      :title="t('editor.actions.duplicate.work')"
      :description="
        t('editor.actions.duplicateHint', { title: work.title, n: work.releases.length })
      "
      :confirm-label="t('editor.actions.duplicateNow')"
      :busy="duplicate.isPending.value"
      :error="duplicate.error.value?.message"
      @confirm="duplicateWork"
    />
    <MoveCopyDialog
      v-model:item="relocating"
      :library-id="editor.libraryId.value"
      @missing="(copy) => editor.startRelease(undefined, copy.id)"
    />
    <MoveReleaseDialog
      v-model:release="relocatingRelease"
      :follow="(moved) => router.push(editorPage({ release: moved }))"
    />
    <MergeWorkDialog
      v-model:work="merging"
      :follow="(merged) => router.replace(editorPage({ workId: merged.id }))"
    />
    <DeleteEntryDialog v-model:entry="doomed" :leave="leaveDeleted" />
    <DeleteCopyDialog
      v-model:item="removing"
      :library-id="editor.libraryId.value"
      @deleted="deleted"
    />
  </form>
</template>
