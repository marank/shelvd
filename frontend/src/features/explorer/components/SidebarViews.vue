<script setup lang="ts">
import { FolderTree, Plus, SlidersHorizontal, UsersRound } from '@lucide/vue'
import { computed, defineAsyncComponent, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import {
  SidebarGroup,
  SidebarGroupAction,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar'
import type { Overview } from '@/api/types'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import {
  useLastView,
  useOverviews,
  useSaveOverview,
  useShareView,
  viewContent,
} from '../composables/useOverviews'
import { useTree } from '../composables/useItems'
import GroupTree from './GroupTree.vue'
import ViewActions from './ViewActions.vue'

const DeleteViewDialog = defineAsyncComponent(() => import('./DeleteViewDialog.vue'))

/** The sidebar's saved views, one's own and below them those others share: open one, its
 * folder tree below the active one, and – on hover – its menu and a + to create a new one. */
const props = defineProps<{ libraryId: string }>()
const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const overviews = useOverviews(() => props.libraryId)
const library = useLibrary(() => props.libraryId)
const save = useSaveOverview(() => props.libraryId)
const share = useShareView(() => props.libraryId)
const role = computed(() => library.data.value?.role)

const own = computed(() => (overviews.data.value ?? []).filter((o) => o.mine))
const others = computed(() => (overviews.data.value ?? []).filter((o) => !o.mine))
const hiddenCount = computed(() => others.value.filter((o) => o.hidden).length)
const showHidden = ref(false)
/** The rows as they stand below each other; `heading` starts the shared ones. */
const rows = computed(() => {
  const shared = others.value.filter((o) => showHidden.value || !o.hidden)
  return [...own.value, ...shared].map((view) => ({ view, heading: view === shared[0] }))
})

const onExplorer = computed(() => route.name === 'explorer')
const lastView = useLastView(() => props.libraryId)
/** On the explorer its view (`v`), elsewhere the view last opened in this library. */
const activeOverviewId = computed(() => {
  const v = route.query.v
  const all = overviews.data.value ?? []
  const fromUrl =
    onExplorer.value && typeof v === 'string' ? all.find((o) => o.id === v) : undefined
  return (fromUrl ?? lastView.value)?.id
})
const activeOverview = computed(() =>
  overviews.data.value?.find((o) => o.id === activeOverviewId.value),
)
const groupBy = computed(() => {
  const g = route.query.g
  if (onExplorer.value && typeof g === 'string') return g.split(',').filter(Boolean)
  return activeOverview.value?.group_by ?? []
})
const tree = useTree(
  () => props.libraryId,
  () => ({
    groupBy: groupBy.value,
    q: '',
    filters: [],
    where: activeOverview.value?.filters ?? [],
    match: activeOverview.value?.match ?? 'all',
  }),
)
const activePath = computed(() => {
  const p = route.query.p
  return onExplorer.value ? (Array.isArray(p) ? p : p ? [p] : []).map(String) : []
})

function openOverview(id: string) {
  void router.push({ name: 'explorer', params: { libraryId: props.libraryId }, query: { v: id } })
}

function openPath(path: string[]) {
  void router.push({
    name: 'explorer',
    params: { libraryId: props.libraryId },
    query: {
      ...(onExplorer.value ? route.query : { v: activeOverviewId.value }),
      p: path,
    },
  })
}

// --- rename in place ---------------------------------------------------------------------
const renamingId = ref<string | null>(null)
const draft = ref('')

function startRename(overview: Overview) {
  renamingId.value = overview.id
  draft.value = overview.name
  // After the menu has closed and handed focus back, so the input keeps it.
  setTimeout(() => {
    const input = document.querySelector<HTMLInputElement>('[data-testid="rename-view-input"]')
    input?.focus()
    input?.select()
  }, 0)
}

async function finishRename() {
  const id = renamingId.value
  if (!id) return
  renamingId.value = null
  const name = draft.value.trim()
  const overview = overviews.data.value?.find((o) => o.id === id)
  if (!overview || !name || name === overview.name) return
  await save.update.mutateAsync({ id, body: { name } })
}

function cancelRename() {
  renamingId.value = null
}

async function keepAsOwn(view: Overview) {
  const position = own.value.length + 1
  const copy = await save.create.mutateAsync({ ...viewContent(view), name: view.name, position })
  openOverview(copy.id)
}

// --- delete ------------------------------------------------------------------------------
const deleting = ref<Overview | null>(null)
const canDelete = computed(() => own.value.length > 1)

async function confirmDelete() {
  const overview = deleting.value
  if (!overview) return
  await save.remove.mutateAsync(overview.id)
  deleting.value = null
  if (onExplorer.value && overview.id === activeOverviewId.value) {
    await nextTick()
    void router.push({ name: 'explorer', params: { libraryId: props.libraryId } })
  }
}
</script>

<template>
  <SidebarGroup class="group/views">
    <SidebarGroupLabel>{{ t('nav.overviews') }}</SidebarGroupLabel>
    <SidebarGroupAction
      as-child
      class="opacity-100 md:opacity-0 group-hover/views:opacity-100 focus-visible:opacity-100"
      :title="t('explorer.newView')"
    >
      <RouterLink
        :to="{ name: 'overview-new', params: { libraryId } }"
        :aria-label="t('explorer.newView')"
        data-testid="new-view"
      >
        <Plus />
      </RouterLink>
    </SidebarGroupAction>
    <SidebarMenu>
      <SidebarMenuItem v-if="overviews.data.value && !own.length">
        <SidebarMenuButton
          data-testid="all-items"
          @click="router.push({ name: 'explorer', params: { libraryId } })"
        >
          <SlidersHorizontal class="size-4" />
          <span>{{ t('nav.allItems') }}</span>
        </SidebarMenuButton>
      </SidebarMenuItem>
      <template v-for="{ view: o, heading } in rows" :key="o.id">
        <li v-if="heading" class="px-2 pt-2 text-xs text-muted-foreground">
          {{ t('explorer.sharedViews') }}
        </li>
        <SidebarMenuItem>
          <div
            v-if="renamingId === o.id"
            class="flex h-8 items-center gap-2 rounded-md px-2 ring-2 pointer-coarse:h-10 ring-sidebar-ring"
          >
            <FolderTree class="size-4 shrink-0" />
            <input
              v-model="draft"
              class="min-w-0 flex-1 bg-transparent text-sm outline-none"
              :aria-label="t('explorer.renameView')"
              data-testid="rename-view-input"
              @keydown.enter.prevent="finishRename"
              @keydown.esc.prevent="cancelRename"
              @blur="finishRename"
            />
          </div>
          <template v-else>
            <SidebarMenuButton
              :is-active="onExplorer && o.id === activeOverviewId && !activePath.length"
              class="pr-8"
              :class="o.hidden && 'opacity-60'"
              @click="openOverview(o.id)"
            >
              <FolderTree class="size-4" />
              <span class="truncate">{{ o.name }}</span>
              <!-- Comes and goes with the ⋮ beside it. -->
              <UsersRound
                v-if="o.mine && o.shared"
                class="ml-auto text-muted-foreground transition-opacity group-focus-within/menu-item:opacity-100 group-hover/menu-item:opacity-100 group-has-[[data-sidebar=menu-action][aria-expanded=true]]/menu-item:opacity-100 md:opacity-0"
                :aria-label="t('explorer.isShared')"
                data-testid="view-shared"
              />
              <span
                v-else-if="!o.mine"
                class="ml-auto max-w-20 shrink-0 truncate text-xs text-muted-foreground"
                >{{ o.owner }}</span
              >
            </SidebarMenuButton>
            <ViewActions
              :view="o"
              :library-id="libraryId"
              :role="role"
              :can-share="canEdit(role)"
              :can-delete="canDelete"
              @rename="startRename(o)"
              @share="share(o)"
              @copy="keepAsOwn(o)"
              @hide="save.hide.mutate({ id: o.id, hidden: !o.hidden })"
              @delete="deleting = o"
            />
          </template>
          <div
            v-if="o.id === activeOverviewId && groupBy.length && tree.data.value?.nodes.length"
            class="mt-0.5 mb-1 ml-2 border-l pl-1"
            data-testid="sidebar-tree"
          >
            <GroupTree :nodes="tree.data.value.nodes" :active="activePath" @open="openPath" />
          </div>
        </SidebarMenuItem>
      </template>
      <li v-if="hiddenCount">
        <button
          type="button"
          class="px-2 py-1 text-xs text-muted-foreground hover:text-foreground pointer-coarse:py-2"
          data-testid="toggle-hidden-views"
          @click="showHidden = !showHidden"
        >
          {{
            showHidden ? t('explorer.concealHidden') : t('explorer.showHidden', { n: hiddenCount })
          }}
        </button>
      </li>
    </SidebarMenu>

    <DeleteViewDialog
      v-if="deleting"
      :name="deleting.name"
      @confirm="confirmDelete"
      @cancel="deleting = null"
    />
  </SidebarGroup>
</template>
