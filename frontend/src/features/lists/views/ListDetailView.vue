<script setup lang="ts">
import { Globe, ListChecks, Lock, Pencil } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'
import { ApiError } from '@/api/errors'
import type { ListEntry } from '@/api/types'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import { Button } from '@/components/ui/button'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Input } from '@/components/ui/input'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { useUiStore, type Layout } from '@/stores/ui'
import EntryActions from '../components/EntryActions.vue'
import PublicLinkCard from '../components/PublicLinkCard.vue'
import {
  useEntries,
  useList,
  useMoveEntry,
  useRemoveEntry,
  useUpdateEntry,
} from '../composables/useLists'
import { useEntrySource } from '../composables/useListSources'

/** The games on one of the person's lists. */
const { t } = useI18n()
const route = useRoute()
const ui = useUiStore()
const listId = computed(() => String(route.params.listId))

const list = useList(listId)
const entries = useEntries(listId)
const updateEntry = useUpdateEntry(listId)
const moveEntry = useMoveEntry(listId)
const removeEntry = useRemoveEntry(listId)

const source = useEntrySource()
const browse = useBrowse({
  source,
  entries: entries.data,
  list: () => `list:${listId.value}`,
  sort: 'position',
  layout: 'list',
  sizes: { list: 'm' },
  words: ({ note, release }) => `${note} ${release.platform.name} ${release.platform.short_name}`,
})
const { groups, count, sort, section, find, layout, size, columns } = browse
const FIELDS: Record<Layout, Parameters<typeof source.label>[0][]> = {
  grid: ['release.year', 'publisher.name'],
  list: ['release.year', 'publisher.name', 'note'],
  table: ['platform.name', 'release.region', 'release.year', 'publisher.name', 'note'],
}
const status = computed(() => t('lists.entries', { n: count.value }, count.value))
const notFound = computed(
  () => list.error.value instanceof ApiError && list.error.value.status === 404,
)
const failed = computed(() => list.error.value ?? entries.error.value)

const busy = computed(() => moveEntry.isPending.value || removeEntry.isPending.value)
const movable = computed(
  () => sort.value.key === 'position' && !sort.value.desc && !section.value && !find.value,
)
const placeOf = (entry: ListEntry) =>
  (entries.data.value ?? []).findIndex(({ id }) => id === entry.id)

async function attempt(change: Promise<unknown>, done?: string) {
  try {
    await change
    if (done) toast.success(done)
    return true
  } catch (error) {
    toast.error(error instanceof Error ? error.message : t('errors.generic'))
    return false
  }
}
const move = (entry: ListEntry, delta: -1 | 1) =>
  attempt(
    moveEntry.mutateAsync({ entries: entries.data.value ?? [], index: placeOf(entry), delta }),
  )
const removeOne = (entry: ListEntry) =>
  attempt(removeEntry.mutateAsync(entry.id), t('lists.removed'))

const noting = ref<ListEntry | null>(null)
const note = ref('')
function editNote(entry: ListEntry) {
  noting.value = entry
  note.value = entry.note
}
async function saveNote() {
  const entry = noting.value
  if (!entry || updateEntry.isPending.value) return
  const value = note.value.trim()
  const saved =
    value === entry.note ||
    (await attempt(
      updateEntry.mutateAsync({ entryId: entry.id, note: value }),
      t('lists.noteSaved'),
    ))
  if (saved) noting.value = null
}
</script>

<template>
  <div
    v-if="notFound"
    class="flex flex-1 flex-col items-center justify-center gap-4 p-10 text-center"
  >
    <p class="text-muted-foreground">{{ t('lists.notFound') }}</p>
    <Button as-child variant="outline">
      <RouterLink :to="{ name: 'lists' }">{{ t('lists.backToLists') }}</RouterLink>
    </Button>
  </div>

  <BrowsePage
    v-else
    :title="list.data.value?.name ?? ''"
    :count="entries.data.value && count"
    :status="status"
    :error="failed"
    data-testid="ListDetailView"
  >
    <template #path>
      <RouterLink :to="{ name: 'lists' }" class="hover:text-foreground" data-testid="to-lists">
        {{ t('lists.title') }}
      </RouterLink>
    </template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <template v-if="list.data.value">
          <Popover>
            <PopoverTrigger as-child>
              <Button
                variant="outline"
                size="icon-sm"
                :aria-label="t('lists.publicLink')"
                :title="t('lists.publicLink')"
                data-testid="share-list"
              >
                <Globe v-if="list.data.value.public_token" />
                <Lock v-else />
              </Button>
            </PopoverTrigger>
            <PopoverContent align="end" class="w-96 p-0">
              <PublicLinkCard
                :list-id="listId"
                :token="list.data.value.public_token"
                class="border-0 bg-transparent"
              />
            </PopoverContent>
          </Popover>
          <Button as-child variant="outline" size="sm">
            <RouterLink :to="{ name: 'list-edit', params: { listId } }" data-testid="edit-list">
              <Pencil /> {{ t('actions.edit') }}
            </RouterLink>
          </Button>
        </template>
      </BrowseControls>
    </template>

    <p
      v-if="list.data.value?.description"
      class="max-w-prose text-sm whitespace-pre-line text-muted-foreground"
    >
      {{ list.data.value.description }}
    </p>
    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="FIELDS[layout]"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="entries.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #overlay="{ entry }">
        <span v-if="ui.coverBadges" class="absolute bottom-1.5 left-1.5">
          <PlatformBadge :platform="entry.release.platform" />
        </span>
      </template>
      <template #badge="{ entry }">
        <PlatformBadge :platform="entry.release.platform" class="shrink-0" />
      </template>
      <template #actions="{ entry }">
        <EntryActions
          :title="entry.release.title"
          :first="placeOf(entry) === 0"
          :last="placeOf(entry) === (entries.data.value?.length ?? 0) - 1"
          :movable="movable"
          :busy="busy"
          @note="editNote(entry)"
          @move="(delta) => move(entry, delta)"
          @remove="removeOne(entry)"
        />
      </template>
      <template #empty>
        <p v-if="entries.data.value?.length" class="text-sm text-muted-foreground">
          {{ t('browse.nothingFound') }}
        </p>
        <Empty v-else class="mx-auto max-w-lg border">
          <EmptyHeader>
            <EmptyMedia variant="icon"><ListChecks /></EmptyMedia>
            <EmptyTitle>{{ t('lists.noEntriesTitle') }}</EmptyTitle>
            <EmptyDescription>{{ t('lists.noEntriesText') }}</EmptyDescription>
          </EmptyHeader>
        </Empty>
      </template>
    </BrowseCollection>

    <template #aside>
      <ConfirmDialog
        :open="!!noting"
        :title="t('lists.note')"
        :description="noting?.release.title"
        :confirm-label="t('actions.save')"
        :busy="updateEntry.isPending.value"
        harmless
        @update:open="(open) => !open && (noting = null)"
        @confirm="saveNote"
      >
        <Input
          v-model="note"
          :placeholder="t('lists.notePlaceholder')"
          :aria-label="t('lists.note')"
          data-testid="entry-note"
          @keydown.enter.prevent="saveNote"
        />
      </ConfirmDialog>
    </template>
  </BrowsePage>
</template>
