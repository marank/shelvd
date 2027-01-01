<script setup lang="ts">
import { onKeyStroke, useMediaQuery } from '@vueuse/core'
import { ChevronRight, HandCoins, SearchX } from '@lucide/vue'
import { computed, defineAsyncComponent, nextTick, ref, useTemplateRef, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import { useQueryClient } from '@tanstack/vue-query'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import BrowseBar from '@/components/browse/BrowseBar.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import type { Group } from '@/components/browse/source'
import { useCollapsed } from '@/components/browse/useCollapsed'
import { Button } from '@/components/ui/button'
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty'
import { Spinner } from '@/components/ui/spinner'
import type { GroupNode, Item, Section } from '@/api/types'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { rememberItem } from '@/features/items/composables/useItem'
import { usePlatforms } from '@/features/library/composables/useReference'
import { flyCover } from '@/lib/flyCover'
import { useGroupLabel } from '@/lib/labels'
import { useUiStore } from '@/stores/ui'
import DetailPane from '../components/DetailPane.vue'
import FolderGrid from '../components/FolderGrid.vue'
import ViewControls from '../components/ViewControls.vue'
import ViewMenu from '../components/ViewMenu.vue'
import ViewNameInput from '../components/ViewNameInput.vue'
import { NO_FIELD_CHANGES, useExplorerState } from '../composables/useExplorerState'
import {
  PRESENTATIONS,
  formatSort,
  shownFields as fieldsFor,
  useFieldSort,
  type ItemFieldKey,
  type SortLevel,
  useFieldLabel,
} from '@/lib/itemFields'
import { useItems, useTree } from '../composables/useItems'
import { useItemSource } from '../composables/useItemSource'
import { useKeepPlace } from '../composables/useKeepPlace'
import { useLoadAhead } from '../composables/useLoadAhead'
import { useSaveOverview } from '../composables/useOverviews'

const DeleteViewDialog = defineAsyncComponent(() => import('../components/DeleteViewDialog.vue'))

const { t, n } = useI18n()
const client = useQueryClient()
const router = useRouter()
const ui = useUiStore()
const label = useGroupLabel()
const fieldLabel = useFieldLabel()
const state = useExplorerState()
const library = useLibrary(state.libraryId)
const platforms = usePlatforms()
const saveOverview = useSaveOverview(state.libraryId)
const desktop = useMediaQuery('(min-width: 1024px)')

const tree = useTree(state.libraryId, () => ({
  groupBy: state.groupBy.value,
  q: state.query.value,
  filters: [],
  where: state.where.value,
  match: state.match.value,
}))
const items = useItems(state.libraryId, () => ({
  q: state.query.value,
  filters: state.filters.value,
  where: state.where.value,
  match: state.match.value,
  sort: formatSort(state.sort.value),
  section: state.section.value,
}))

const loaded = computed(() => items.data.value?.pages.flatMap((page) => page.items) ?? [])

// --- table column sort: only while the page is open (not in the URL, never saved) ------
const columnSort = ref<SortLevel | null>(null)
const source = useItemSource()
const sortItems = useFieldSort()
const tableSorted = computed(() => state.layout.value === 'table' && !!columnSort.value)
// --- sections: the list in groups under collapsible headings ---------------------------
const sections = computed<Section[]>(() =>
  state.section.value ? (items.data.value?.pages[0]?.sections ?? []) : [],
)
const folded = useCollapsed(
  () => `${state.libraryId.value}|${state.section.value}`,
  () => sections.value.map((s) => s.key),
)

function ordered(list: Item[]): Item[] {
  return tableSorted.value ? sortItems(list, columnSort.value!.key, columnSort.value!.desc) : list
}
const groups = computed<Group<Item>[]>(() => {
  if (!sections.value.length) return [{ key: '', entries: ordered(loaded.value), open: true }]
  return sections.value.map(({ key, field, label: name, count, value, start }) => ({
    key,
    heading: {
      label: label(field, key, name),
      count,
      note: Number(value) > 0 ? n(Number(value), 'currency') : undefined,
    },
    entries: ordered(loaded.value.slice(start, start + count)),
    open: folded.isOpen(key),
  }))
})
/** Items in the order they're shown (and arrow keys walk); folded-in sections don't count. */
const shown = computed(() => groups.value.flatMap((g) => (g.open ? g.entries : [])))
/** Whether an open section still has rows to load (folded-in ones need none). */
const wantMore = computed(
  () =>
    items.hasNextPage.value &&
    (!sections.value.length ||
      sections.value.some((s) => folded.isOpen(s.key) && s.start + s.count > loaded.value.length)),
)
/** Header click: ascending → descending → the view's own order. */
function sortBy(key: ItemFieldKey) {
  const current = columnSort.value
  if (current?.key !== key) columnSort.value = { key, desc: false }
  else if (!current.desc) columnSort.value = { key, desc: true }
  else columnSort.value = null
}
// Sorting only some of the items would be wrong: fetch the rest while a column sort is on.
watchEffect(() => {
  if (tableSorted.value && items.hasNextPage.value && !items.isFetchingNextPage.value) {
    void items.fetchNextPage()
  }
})
const total = computed(() => items.data.value?.pages[0]?.count ?? 0)

/** The nodes along the open path; the last one's children are shown as folders. */
const trail = computed(() => {
  const nodes: GroupNode[] = []
  let level = tree.data.value?.nodes ?? []
  for (const key of state.path.value) {
    const node = level.find((n) => n.key === key)
    if (!node) break
    nodes.push(node)
    level = node.children
  }
  return { nodes, children: level }
})
const viewName = computed(() => state.overview.value?.name ?? t('nav.allItems'))
/** The open folder, else the view itself. */
const title = computed(() => {
  const node = trail.value.nodes[trail.value.nodes.length - 1]
  return node && state.path.value.length ? label(node.field, node.key, node.label) : viewName.value
})
const folders = computed(() =>
  state.overview.value?.show_folders !== false &&
  state.path.value.length < state.groupBy.value.length
    ? trail.value.children
    : [],
)

const page = useTemplateRef<InstanceType<typeof BrowsePage>>('page')
const scroller = () => page.value?.scroller ?? null
useLoadAhead({
  scroller,
  end: useTemplateRef<HTMLElement>('end'),
  ready: () => wantMore.value && !items.isFetchingNextPage.value,
  loaded: () => loaded.value.length,
  load: () => void items.fetchNextPage(),
})

// --- saved views ----------------------------------------------------------------------
/** Shared by somebody else: opened as it is, changes can only become a view of one's own. */
const foreign = computed(() => state.overview.value?.mine === false)
async function saveView() {
  const overview = state.overview.value
  if (!overview) {
    void router.push(saveAsNewTo.value)
    return
  }
  await saveOverview.update.mutateAsync({
    id: overview.id,
    body: {
      group_by: state.groupBy.value,
      section: state.section.value,
      sort: formatSort(state.sort.value),
      fields: state.fields.value,
    },
  })
  toast.success(t('explorer.viewSaved'))
  void state.navigate(
    { g: undefined, s: undefined, sort: undefined, ...NO_FIELD_CHANGES },
    'replace',
  )
}

/** The view's own fields for this layout, else its defaults. */
const shownFields = computed(() => {
  const fields = fieldsFor(state.fields.value, state.layout.value)
  // A row of the list has the platform's badge anyway.
  return state.layout.value === 'list' ? fields.filter((key) => key !== 'platform.name') : fields
})

const saveAsNewTo = computed(() => ({
  name: 'overview-new',
  params: { libraryId: state.libraryId.value },
  query: {
    // Its filters come along from the view itself.
    from: state.overview.value?.id,
    name: foreign.value ? state.overview.value?.name : undefined,
    g: state.groupBy.value.join(','),
    s: state.section.value || undefined,
    sort: formatSort(state.sort.value),
    layout: state.layout.value,
    ...Object.fromEntries(
      PRESENTATIONS.map((p) => [`f_${p}`, state.fields.value[p].join(',') || undefined]),
    ),
  },
}))
const renaming = ref(false)
const deleting = ref(false)

// --- items and the detail column -------------------------------------------------------
/** Grid and list have a size each. */
const pictureSize = computed({
  get: () => (state.layout.value === 'list' ? ui.listSize : ui.gridSize),
  set: (value) => {
    if (state.layout.value === 'list') ui.listSize = value
    else ui.gridSize = value
  },
})
/** Switched on, the column stays, with or without something to show. */
const paneOpen = computed(() => ui.detailPane && desktop.value)

/** Shows a copy in the detail column, at once with what the list knows of it. */
function select(item: Item) {
  rememberItem(client, item)
  void state.selectItem(item.id)
}

/** With the detail column on, a click selects; otherwise it opens the copy's page. */
function openItem(item: Item, event: Event) {
  if (paneOpen.value) return select(item)
  // The page starts with what the list knows, so the cover has somewhere to fly to at once.
  rememberItem(client, item)
  void flyCover(event.currentTarget as Element | null, () =>
    router.push({ name: 'item', params: { itemId: item.id } }),
  )
}

function isTyping(event: KeyboardEvent): boolean {
  const target = event.target as HTMLElement | null
  return (
    !!target &&
    (['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName) || target.isContentEditable)
  )
}

function step(delta: number) {
  const list = shown.value
  if (!list.length) return
  const index = list.findIndex((i) => i.id === state.itemId.value)
  const next = list[Math.min(list.length - 1, Math.max(0, index + delta))]
  if (!next) return
  select(next)
  void nextTick(() =>
    document.querySelector(`[data-item-id="${next.id}"]`)?.scrollIntoView({ block: 'nearest' }),
  )
}

// Keyboard: arrows move the selection while the detail column is open, Esc takes it back.
onKeyStroke(['ArrowDown', 'ArrowRight', 'ArrowUp', 'ArrowLeft', 'Escape'], (event) => {
  if (
    !paneOpen.value ||
    (event.key === 'Escape' && !state.itemId.value) ||
    isTyping(event) ||
    document.querySelector('[role="dialog"], [role="menu"], [role="listbox"]')
  )
    return
  event.preventDefault()
  if (event.key === 'Escape') void state.selectItem(undefined)
  else step(event.key === 'ArrowDown' || event.key === 'ArrowRight' ? 1 : -1)
})

function setDetailPane(on: boolean) {
  ui.detailPane = on
  if (on && !state.itemId.value && loaded.value[0]) select(loaded.value[0])
  if (!on) void state.selectItem(undefined)
}

const collection = useTemplateRef<{ width: number }>('collection')
useKeepPlace({
  scroller,
  selected: () => (paneOpen.value ? state.itemId.value : undefined),
  width: () => collection.value?.width ?? 0,
})
const lentTo = ({ active_loan: loan }: Item) =>
  loan?.borrower ? t('explorer.lentTo', { name: loan.borrower.name }) : t('items.lent')

/** Sum of the collector's values of everything shown (the open folder, or all). */
const totalValue = computed(() => {
  const node = trail.value.nodes[trail.value.nodes.length - 1]
  const raw = node && state.path.value.length ? node.value : tree.data.value?.total_value
  return Number(raw ?? 0)
})

const statusLine = computed(() => {
  const parts = [t('common.items', { n: total.value }, total.value)]
  if (totalValue.value > 0) {
    parts.push(t('common.value', { value: n(totalValue.value, 'currency') }))
  }
  if (state.groupBy.value.length) {
    parts.push(state.groupBy.value.map((f) => fieldLabel(f)).join(' · '))
  }
  if (state.section.value) {
    parts.push(`${t('browse.sections')}: ${fieldLabel(state.section.value)}`)
  }
  if (state.query.value) parts.push(`"${state.query.value}"`)
  return parts.join('  ·  ')
})
</script>

<template>
  <BrowsePage ref="page" :title="title" :count="total" :status="statusLine">
    <!-- Where this folder sits: library › view › parent folders. -->
    <template #path>
      <span class="min-w-0 truncate" data-testid="crumb-library">{{
        library.data.value?.name
      }}</span>
      <template v-if="state.path.value.length">
        <ChevronRight class="size-3 shrink-0" />
        <button
          type="button"
          class="min-w-0 truncate uppercase hover:text-foreground"
          data-testid="crumb-root"
          @click="state.openPath([])"
        >
          {{ viewName }}
        </button>
        <template v-for="(node, index) in trail.nodes.slice(0, -1)" :key="node.key">
          <ChevronRight class="size-3 shrink-0" />
          <button
            type="button"
            class="min-w-0 truncate uppercase hover:text-foreground"
            @click="state.openPath(state.path.value.slice(0, index + 1))"
          >
            {{ label(node.field, node.key, node.label) }}
          </button>
        </template>
      </template>
    </template>
    <template v-if="renaming && state.overview.value" #title>
      <ViewNameInput
        class="rounded-md text-xl font-semibold tracking-tight ring-2 ring-ring md:text-2xl"
        :view="state.overview.value"
        :library-id="state.libraryId.value"
        @done="renaming = false"
      />
    </template>
    <!-- View buttons and the view's ⋮ menu stay together on the right. -->
    <template #controls>
      <BrowseBar :changed="state.dirty.value ? t('explorer.unsaved') : undefined">
        <ViewControls
          :sort="state.sort.value"
          :layout="state.layout.value"
          :section="state.section.value"
          :all-collapsed="folded.all.value"
          :size="pictureSize"
          :detail-pane="ui.detailPane"
          @size="pictureSize = $event"
          :fields="state.fields.value"
          @fields="state.setFields"
          @sort="
            (levels) => {
              columnSort = null
              state.setSort(levels)
            }
          "
          @layout="state.setLayout"
          @detail-pane="setDetailPane"
          @section="state.setSection"
          @toggle-all="folded.toggleAll"
          :columns="ui.listColumns"
          @columns="ui.listColumns = $event"
        />
        <ViewMenu
          :view="state.overview.value"
          :library-id="state.libraryId.value"
          :dirty="state.dirty.value"
          :save-as-new-to="saveAsNewTo"
          :renaming="renaming"
          @save="saveView"
          @rename="renaming = true"
          @delete="deleting = true"
        />
      </BrowseBar>
    </template>

    <FolderGrid
      v-if="folders.length"
      :nodes="folders"
      :platforms="platforms.data.value ?? []"
      @open="(key) => state.openPath([...state.path.value, key])"
    />
    <section>
      <BrowseCollection
        ref="collection"
        :source="source"
        :groups="groups"
        :fields="shownFields"
        :layout="state.layout.value"
        :size="pictureSize"
        :columns="ui.listColumns"
        :pending="items.isPending.value"
        :selected-id="paneOpen ? state.itemId.value : undefined"
        :sort="tableSorted ? columnSort : null"
        @sort-by="sortBy"
        @toggle="folded.toggle"
        @open="openItem"
      >
        <template #overlay="{ entry }">
          <!-- Many boxes show their platform themselves: the badge can be left out. -->
          <span
            v-if="ui.coverBadges"
            class="absolute bottom-1.5 left-1.5"
            data-testid="cover-badge"
          >
            <PlatformBadge :platform="entry.release.platform" />
          </span>
          <span
            v-if="entry.active_loan"
            class="absolute top-1.5 right-1.5 inline-flex items-center gap-1 rounded-sm bg-warning px-1.5 py-0.5 text-[10px] font-semibold text-black/80"
            :title="lentTo(entry)"
          >
            <HandCoins class="size-3" />
            {{ entry.active_loan.borrower?.name ?? t('items.lent') }}
          </span>
          <span
            v-else-if="entry.status !== 'owned'"
            class="absolute top-1.5 right-1.5 rounded-sm bg-background/90 px-1.5 py-0.5 text-[10px] font-medium"
          >
            {{ t(`choices.status.${entry.status}`) }}
          </span>
        </template>
        <template #badge="{ entry, size }">
          <PlatformBadge :platform="entry.release.platform" class="shrink-0" />
          <span
            v-if="entry.active_loan && size !== 's'"
            class="inline-flex shrink-0 items-center gap-1 rounded-sm bg-warning px-1.5 py-0.5 text-[10px] font-semibold text-black/80"
          >
            <HandCoins class="size-3 shrink-0" />
            <span class="max-w-32 truncate">{{ lentTo(entry) }}</span>
          </span>
        </template>
        <template #mark="{ entry, place }">
          <HandCoins
            v-if="entry.active_loan"
            class="shrink-0 text-warning"
            :class="place === 'table' ? 'size-3.5' : 'size-4'"
            :aria-label="lentTo(entry)"
          />
        </template>
        <template #cell="{ entry, field, text }">
          <PlatformBadge v-if="field === 'platform.name'" :platform="entry.release.platform" />
          <template v-else>{{ text || '—' }}</template>
        </template>
        <template #empty>
          <Empty class="border" data-testid="explorer-empty">
            <EmptyHeader>
              <EmptyMedia variant="icon"><SearchX /></EmptyMedia>
              <EmptyTitle>
                {{ state.query.value ? t('explorer.noResults') : t('explorer.emptyTitle') }}
              </EmptyTitle>
              <EmptyDescription>
                {{ state.query.value ? t('explorer.noResultsHint') : t('explorer.emptyHint') }}
              </EmptyDescription>
            </EmptyHeader>
            <EmptyContent v-if="!state.query.value && canEdit(library.data.value?.role)">
              <Button @click="ui.openAdd(state.libraryId.value, 'scan')">
                {{ t('actions.addGame') }}
              </Button>
            </EmptyContent>
          </Empty>
        </template>
      </BrowseCollection>
      <div ref="end" class="flex justify-center py-4">
        <Button
          v-if="wantMore"
          variant="ghost"
          size="sm"
          :disabled="items.isFetchingNextPage.value"
          data-testid="load-more"
          @click="items.fetchNextPage()"
        >
          <Spinner v-if="items.isFetchingNextPage.value" />
          {{ t('actions.loadMore') }}
        </Button>
      </div>
    </section>

    <template #aside>
      <Transition name="pane">
        <DetailPane
          v-if="paneOpen"
          :library-id="state.libraryId.value"
          :item-id="state.itemId.value"
          :fields="fieldsFor(state.fields.value, 'detail')"
          @close="state.selectItem(undefined)"
        />
      </Transition>
      <DeleteViewDialog
        v-if="deleting && state.overview.value"
        :view="state.overview.value"
        :library-id="state.libraryId.value"
        @close="deleting = false"
      />
    </template>
  </BrowsePage>
</template>
