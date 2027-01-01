<script setup lang="ts">
import { MapPinned, Pencil, Plus, Trash2 } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import type { Location } from '@/api/types'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import { useConfirm } from '@/components/app/useConfirm'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import EntryMenu from '@/components/browse/EntryMenu.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import { Button } from '@/components/ui/button'
import { DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { useLocations } from '@/features/library/composables/useReference'
import { KIND_ICONS } from '../composables/locationTree'
import { useLocationMutations } from '../composables/useLocationMutations'
import { useLocationSource } from '../composables/useLocationSource'

/** Where the copies of a library are: rooms, in them shelves, in these boxes … */
const { t } = useI18n()
const route = useRoute()
const libraryId = computed(() => String(route.params.libraryId ?? ''))
const library = useLibrary(libraryId)
const editable = computed(() => canEdit(library.data.value?.role))
const locations = useLocations(libraryId)

const newPage = (parent?: Location) => ({
  name: 'location-new',
  params: { libraryId: libraryId.value },
  query: parent ? { parent: parent.id } : {},
})
const editPage = (location: Location) => ({
  name: 'location-edit',
  params: { libraryId: libraryId.value, locationId: location.id },
})

const source = useLocationSource(libraryId, locations.data)
const browse = useBrowse({
  source,
  entries: locations.data,
  list: 'locations',
  layouts: ['tree', 'list', 'table'],
  layout: 'tree',
  columns: 'auto',
  section: 'within',
  words: (location) => `${source.text('kind', location)} ${location.notes}`,
})
const { groups, tree, count, sort, section, layout, size, columns } = browse
type Field = Parameters<typeof source.label>[0]
const FIELDS: Record<'tree' | 'list' | 'table', Field[]> = {
  tree: ['kind', 'count', 'total'],
  list: ['kind', 'within', 'count', 'total'],
  table: ['kind', 'within', 'count', 'total'],
}
// What heads the section needn't stand in each of its rows.
const fields = computed(() => FIELDS[layout.value].filter((key) => key !== section.value))
const status = computed(() => t('manage.locations.count', { n: count.value }, count.value))

const { remove } = useLocationMutations(libraryId)
const deleting = useConfirm(async (location: Location) => {
  await remove.mutateAsync(location.id)
  return t('manage.locations.deleted', { name: location.name })
})
</script>

<template>
  <BrowsePage
    :title="t('manage.locations.title')"
    :count="locations.data.value && count"
    :status="status"
    :error="locations.error.value"
    data-testid="LocationsView"
  >
    <template #path>{{ library.data.value?.name }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <Button v-if="editable" as-child size="sm">
          <RouterLink :to="newPage()" data-testid="location-new">
            <Plus /> {{ t('manage.locations.newTitle') }}
          </RouterLink>
        </Button>
      </BrowseControls>
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :tree="tree"
      :fields="fields"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="locations.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #picture="{ entry }">
        <span class="grid place-items-center rounded-md bg-muted text-muted-foreground">
          <component :is="KIND_ICONS[entry.kind]" class="size-4" />
        </span>
      </template>
      <template v-if="editable" #actions="{ entry }">
        <EntryMenu :label="t('manage.locations.actions', { name: entry.name })">
          <DropdownMenuItem as-child>
            <RouterLink :to="newPage(entry)" data-testid="location-add-child">
              <Plus /> {{ t('manage.locations.addInside') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem as-child>
            <RouterLink :to="editPage(entry)" data-testid="location-edit">
              <Pencil /> {{ t('actions.edit') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            variant="destructive"
            data-testid="location-delete"
            @select="deleting.ask(entry)"
          >
            <Trash2 /> {{ t('actions.delete') }}
          </DropdownMenuItem>
        </EntryMenu>
      </template>
      <template #empty>
        <p v-if="locations.data.value?.length" class="text-sm text-muted-foreground">
          {{ t('browse.nothingFound') }}
        </p>
        <Empty v-else class="mx-auto max-w-lg border" data-testid="locations-empty">
          <EmptyHeader>
            <EmptyMedia variant="icon"><MapPinned /></EmptyMedia>
            <EmptyTitle>{{ t('manage.locations.emptyTitle') }}</EmptyTitle>
            <EmptyDescription>{{ t('manage.locations.emptyHint') }}</EmptyDescription>
          </EmptyHeader>
          <EmptyContent v-if="editable">
            <Button as-child variant="outline">
              <RouterLink :to="newPage()">
                <Plus /> {{ t('manage.locations.newTitle') }}
              </RouterLink>
            </Button>
          </EmptyContent>
        </Empty>
      </template>
    </BrowseCollection>

    <template #aside>
      <ConfirmDialog
        v-model:open="deleting.open"
        :title="t('manage.locations.deleteTitle', { name: deleting.entry?.name ?? '' })"
        :description="t('manage.locations.deleteHint')"
        :busy="deleting.busy"
        :error="deleting.error"
        @confirm="deleting.confirm"
      />
    </template>
  </BrowsePage>
</template>
