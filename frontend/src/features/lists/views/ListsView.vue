<script setup lang="ts">
import { Globe, ListChecks, Plus } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty'
import TermMark from '@/features/terms/components/TermMark.vue'
import type { Layout } from '@/stores/ui'
import { useLists } from '../composables/useLists'
import { useListSource } from '../composables/useListSources'

/** The person's own lists. */
const { t } = useI18n()
const lists = useLists()
const source = useListSource()
const browse = useBrowse({
  source,
  entries: lists.data,
  list: 'lists',
  layout: 'list',
  columns: 'auto',
  words: (list) => list.description,
})
const { groups, count, sort, layout, size, columns } = browse
const FIELDS: Record<Layout, Parameters<typeof source.label>[0][]> = {
  grid: ['entries'],
  list: ['entries', 'about'],
  table: ['about', 'created', 'entries'],
}
const status = computed(() => t('lists.count', { n: count.value }, count.value))
</script>

<template>
  <BrowsePage
    :title="t('lists.title')"
    :count="lists.data.value && count"
    :status="status"
    :error="lists.error.value"
    data-testid="ListsView"
  >
    <template #path>{{ t('nav.personal') }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <Button as-child size="sm">
          <RouterLink :to="{ name: 'list-new' }" data-testid="new-list">
            <Plus /> {{ t('lists.newList') }}
          </RouterLink>
        </Button>
      </BrowseControls>
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="FIELDS[layout]"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="lists.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #picture="{ entry }">
        <TermMark :name="entry.name" :image-url="null" class="size-full" />
      </template>
      <template #overlay="{ entry }">
        <Badge
          v-if="entry.public_token"
          variant="secondary"
          class="absolute bottom-1.5 left-1.5"
          data-testid="public-badge"
        >
          <Globe /> {{ t('lists.public') }}
        </Badge>
      </template>
      <template #badge="{ entry }">
        <Badge v-if="entry.public_token" variant="secondary" data-testid="public-badge">
          <Globe /> {{ t('lists.public') }}
        </Badge>
      </template>
      <template #mark="{ entry, place }">
        <Globe
          v-if="entry.public_token && place === 'table'"
          class="size-3.5 shrink-0 text-muted-foreground"
          :aria-label="t('lists.public')"
          data-testid="public-badge"
        />
      </template>
      <template #empty>
        <p v-if="lists.data.value?.length" class="text-sm text-muted-foreground">
          {{ t('browse.nothingFound') }}
        </p>
        <Empty v-else class="mx-auto max-w-lg border">
          <EmptyHeader>
            <EmptyMedia variant="icon"><ListChecks /></EmptyMedia>
            <EmptyTitle>{{ t('lists.emptyTitle') }}</EmptyTitle>
            <EmptyDescription>{{ t('lists.emptyText') }}</EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button as-child variant="outline">
              <RouterLink :to="{ name: 'list-new' }" data-testid="new-list-empty">
                <Plus /> {{ t('lists.newList') }}
              </RouterLink>
            </Button>
          </EmptyContent>
        </Empty>
      </template>
    </BrowseCollection>
  </BrowsePage>
</template>
