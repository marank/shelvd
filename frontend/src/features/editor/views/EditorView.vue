<script setup lang="ts">
// The one editor for a game, its releases and its copies. Admins see the three levels and
// everything on them; who only keeps copies edits theirs and reads the rest.
import { useEventListener } from '@vueuse/core'
import { ArrowLeft, ArrowRightLeft, Disc3, Merge } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { onBeforeRouteLeave, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'
import { toast } from 'vue-sonner'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import ForbiddenView from '@/features/library/views/ForbiddenView.vue'
import { useAuthStore } from '@/stores/auth'
import { backTarget } from '@/features/works/composables/form'
import type { ItemFieldKey } from '@/lib/itemFields'
import EditorBar from '../components/EditorBar.vue'
import EditorSection from '../components/EditorSection.vue'
import EditorTree from '../components/EditorTree.vue'
import FieldFinder from '../components/FieldFinder.vue'
import ItemFields from '../components/ItemFields.vue'
import LockedFacts from '../components/LockedFacts.vue'
import ReleaseFields from '../components/ReleaseFields.vue'
import ValueChain from '../components/ValueChain.vue'
import WorkFields from '../components/WorkFields.vue'
import { provideEditor } from '../composables/useEditor'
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
const auth = useAuthStore()
const editor = provideEditor()
const { work, release, item, can, simple, ready, allowed, changes, library } = editor
const labels = useEditorLabels()

const here = computed(() => ({ back: route.fullPath }))
const back = computed<RouteLocationRaw>(() => {
  if (route.query.back) return backTarget(route.query.back)
  if (item.value) return { name: 'item', params: { itemId: item.value.id } }
  if (release.value) return { name: 'release', params: { releaseId: release.value.id } }
  return { name: 'work', params: { workId: editor.workId.value } }
})
const showTree = computed(() => !simple.value || (can.value.item && editor.items.value.length > 1))

async function save() {
  if (!changes.value.length || editor.save.isPending.value) return
  const target = back.value
  try {
    await editor.save.mutateAsync()
  } catch {
    return // shown in the bar
  }
  editor.discard()
  toast.success(t('items.saved'))
  void router.push(target)
}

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
    class="flex flex-1 flex-col"
    novalidate
    data-testid="editor"
    @submit.prevent="save"
  >
    <header class="flex flex-wrap items-end gap-x-6 gap-y-3 border-b px-4 py-3 md:px-6">
      <div class="min-w-0 flex-1 basis-60">
        <RouterLink
          :to="back"
          class="mb-1 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
          data-testid="edit-back"
        >
          <ArrowLeft class="size-3.5" /> {{ t('actions.back') }}
        </RouterLink>
        <h1 class="text-lg font-semibold tracking-tight break-words">
          {{ simple && item ? item.title : work.title }}
        </h1>
        <p class="text-sm text-muted-foreground">
          {{ simple ? t('items.editCopy') : t('actions.edit') }}
        </p>
      </div>
      <FieldFinder v-if="!simple" />
    </header>

    <div class="flex-1">
      <div
        class="mx-auto grid max-w-6xl grid-cols-1 items-start gap-4 px-4 py-4 md:px-6 lg:gap-6"
        :class="showTree && 'lg:grid-cols-[17rem_minmax(0,1fr)]'"
      >
        <EditorTree
          v-if="showTree"
          class="lg:sticky lg:top-4 lg:max-h-[calc(100dvh-9rem)] lg:overflow-y-auto"
        />
        <div class="min-w-0 space-y-4" :class="!showTree && 'mx-auto w-full max-w-4xl'">
          <template v-if="!simple">
            <ValueChain v-if="release" />
            <EditorSection
              level="work"
              :title="work.title"
              :reach="t('editor.reach.work', { n: work.releases.length }, work.releases.length)"
              :locked="!can.work"
            >
              <WorkFields v-if="can.work" />
              <LockedFacts
                v-else-if="work.releases[0]"
                :release="work.releases[0]"
                :fields="WORK_FACTS"
              />
              <template v-if="auth.isAdmin" #actions>
                <Button as-child size="sm" variant="ghost" data-testid="merge-work">
                  <RouterLink
                    :to="{ name: 'work-merge', params: { workId: work.id }, query: here }"
                  >
                    <Merge class="size-4" /> {{ t('works.mergeMenu') }}
                  </RouterLink>
                </Button>
              </template>
            </EditorSection>
            <EditorSection
              v-if="release"
              level="release"
              :title="labels.release(release)"
              :reach="t('editor.reach.release')"
              :locked="!can.release"
            >
              <ReleaseFields v-if="can.release" :key="release.id" />
              <LockedFacts v-else :release="release" :fields="RELEASE_FACTS" />
              <template v-if="auth.isAdmin" #actions>
                <Button as-child size="sm" variant="ghost" data-testid="move-release">
                  <RouterLink
                    :to="{ name: 'release-move', params: { releaseId: release.id }, query: here }"
                  >
                    <ArrowRightLeft class="size-4" /> {{ t('works.moveRelease') }} …
                  </RouterLink>
                </Button>
              </template>
            </EditorSection>
          </template>

          <EditorSection
            v-if="item && can.item"
            level="item"
            :title="labels.fullCopy(item)"
            :reach="t('editor.reach.item', { library: library?.name ?? '' })"
          >
            <ItemFields :key="item.id" />
            <template v-if="!simple" #actions>
              <Button as-child size="sm" variant="ghost" data-testid="other-release">
                <RouterLink :to="{ name: 'item-release', params: { itemId: item.id } }">
                  <Disc3 class="size-4" /> {{ t('items.release.title') }} …
                </RouterLink>
              </Button>
            </template>
          </EditorSection>

          <section
            v-if="simple && item"
            class="@container rounded-xl border bg-muted/30 p-4"
            data-testid="editor-catalog"
          >
            <h2 class="text-sm font-semibold">{{ t('editor.catalog.title') }}</h2>
            <p class="mb-4 text-xs text-muted-foreground">{{ t('editor.catalog.hint') }}</p>
            <LockedFacts :release="item.release" :fields="[...RELEASE_FACTS, ...WORK_FACTS]" />
            <div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-2 border-t pt-3">
              <p class="text-sm">{{ t('editor.catalog.differs') }}</p>
              <Button as-child size="sm" variant="outline" data-testid="other-release">
                <RouterLink :to="{ name: 'item-release', params: { itemId: item.id } }">
                  <Disc3 class="size-4" /> {{ t('editor.catalog.choose') }}
                </RouterLink>
              </Button>
            </div>
          </section>
        </div>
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
  </form>
</template>
