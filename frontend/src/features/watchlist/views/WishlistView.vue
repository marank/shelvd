<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import { useUiStore, type Layout } from '@/stores/ui'
import { Heart, Plus } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import type { Tracking } from '@/api/types'
import { Button } from '@/components/ui/button'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { canEdit } from '@/features/library/composables/useLibraries'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import ControlRow from '@/components/browse/ControlRow.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import StatusBadge from '../components/StatusBadge.vue'
import WishActions from '../components/WishActions.vue'
import { useDeleteTracking, useTrackings } from '../composables/useWatchlist'
import { useWishSource } from '../composables/useWishSource'
import { platformsOf } from '../lib/platforms'

const auth = useAuthStore()
const ui = useUiStore()
const { t } = useI18n()
const current = useCurrentLibrary()

const scope = ref<'mine' | 'all'>('mine')
const trackings = useTrackings(() => scope.value === 'mine')
const remove = useDeleteTracking()
const deleting = ref<Tracking | null>(null)

const deleteText = computed(() => {
  const title = deleting.value?.release.title ?? ''
  const several = (deleting.value?.releases.length ?? 0) > 1
  return t(several ? 'tracking.delete.textAll' : 'tracking.delete.text', { title })
})

const source = useWishSource()
const browse = useBrowse({
  source,
  entries: trackings.data,
  list: 'wishlist',
  section: 'date',
  sort: 'date',
  layout: 'list',
  sizes: { list: 'm' },
  // Also by what is told with badges: "bought" finds what is bought.
  words: (entry) =>
    [
      source.text('status', entry),
      source.text('platforms', entry),
      ...entry.releases.map((r) => r.platform.short_name),
      entry.shop,
      entry.library?.name,
      entry.user,
    ].join(' '),
})
const { groups, count, sort, layout, size, columns } = browse
const FIELDS: Record<Layout, Parameters<typeof source.label>[0][]> = {
  grid: ['date'],
  list: ['date', 'region', 'shop', 'price', 'by', 'library', 'owned'],
  table: ['date', 'platforms', 'region', 'status', 'shop', 'price', 'by', 'library'],
}
/** The table goes without columns nobody has anything in. */
const fields = computed(() => {
  const entries = trackings.data.value ?? []
  return layout.value === 'table'
    ? FIELDS.table.filter((key) => entries.some((entry) => source.text(key, entry)))
    : FIELDS[layout.value]
})
const status = computed(() => t('tracking.count', { n: count.value }, count.value))

function onScope(value: unknown) {
  if (value === 'mine' || value === 'all') scope.value = value
}

/** With the library you're in, if you may add there: a wish can go to its members too. */
function addWish() {
  const editable = canEdit(current.library.value?.role)
  ui.openAdd(editable ? current.id.value : '', 'search', 'track')
}

async function confirmDelete() {
  const entry = deleting.value
  if (!entry) return
  try {
    await remove.mutateAsync(entry.id)
    deleting.value = null
    toast.success(t('tracking.delete.done'))
  } catch (error) {
    toast.error((error as Error).message)
  }
}
</script>

<template>
  <BrowsePage
    :title="t('tracking.title')"
    :count="trackings.data.value && count"
    :status="status"
    :error="trackings.error.value"
    data-testid="WishlistView"
  >
    <template #path>{{ t('nav.personal') }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <template #settings>
          <ControlRow :label="t('tracking.scope.label')">
            <ToggleGroup
              type="single"
              variant="outline"
              size="sm"
              :model-value="scope"
              :aria-label="t('tracking.scope.label')"
              data-testid="scope"
              @update:model-value="onScope"
            >
              <ToggleGroupItem value="mine" data-testid="scope-mine">
                {{ t('tracking.scope.mine') }}
              </ToggleGroupItem>
              <ToggleGroupItem value="all" data-testid="scope-all">
                {{ t('tracking.scope.all') }}
              </ToggleGroupItem>
            </ToggleGroup>
          </ControlRow>
        </template>
        <Button v-if="auth.canContribute" size="sm" data-testid="add-wish" @click="addWish">
          <Plus /> {{ t('actions.addGame') }}
        </Button>
      </BrowseControls>
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="fields"
      :layout="layout"
      :size="size"
      :columns="columns"
      actions-class="w-28 sm:w-44"
      :pending="trackings.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #overlay="{ entry }">
        <span
          v-if="ui.coverBadges"
          class="absolute inset-x-1.5 bottom-1.5 flex flex-wrap items-end gap-1"
        >
          <PlatformBadge v-for="p in platformsOf(entry)" :key="p.id" :platform="p" />
        </span>
      </template>
      <template #badge="{ entry }">
        <PlatformBadge v-for="p in platformsOf(entry)" :key="p.id" :platform="p" class="shrink-0" />
        <!-- What is only wished for says so by its section. -->
        <StatusBadge v-if="entry.status !== 'watching'" :status="entry.status" class="shrink-0" />
      </template>
      <template #actions="{ entry, place }">
        <WishActions
          :entry="entry"
          :library-id="current.id.value"
          :tile="place === 'tile'"
          @delete="deleting = $event"
        />
      </template>
      <template #empty>
        <p
          v-if="trackings.data.value?.length"
          class="text-sm text-muted-foreground"
          data-testid="no-match"
        >
          {{ t('browse.nothingFound') }}
        </p>
        <Empty v-else class="mx-auto max-w-lg border" data-testid="empty">
          <EmptyHeader>
            <EmptyMedia variant="icon"><Heart /></EmptyMedia>
            <EmptyTitle>{{ t('tracking.emptyTitle') }}</EmptyTitle>
            <EmptyDescription>{{ t('tracking.emptyText') }}</EmptyDescription>
            <EmptyDescription class="flex items-start gap-1.5 text-xs">
              {{ auth.canContribute ? t('tracking.emptyHint') : t('tracking.emptyHintWatch') }}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      </template>
    </BrowseCollection>

    <template #aside>
      <ConfirmDialog
        :open="!!deleting"
        :title="t('tracking.delete.title')"
        :description="deleteText"
        :busy="remove.isPending.value"
        @update:open="(open) => !open && (deleting = null)"
        @confirm="confirmDelete"
      />
    </template>
  </BrowsePage>
</template>
