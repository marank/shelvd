<script setup lang="ts">
// Every proposal of an AI client, also those whose link got lost: waiting and applied ones.
import { ListTodo } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { ChangeSummary } from '@/api/types'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import { localSource } from '@/components/browse/source'
import { useBrowse } from '@/components/browse/useBrowse'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import type { Layout } from '@/stores/ui'
import { useChangeSets } from '../composables/useChangeSet'
import { useChangeValues } from '../composables/useChangeValues'

const { t, d, n } = useI18n()
const { label } = useChangeValues()
const sets = useChangeSets()

function names(row: ChangeSummary) {
  const all = [
    row.view && `${t('assistant.changes.view.new')}: ${row.view}`,
    ...row.games.map((game) => game.title),
  ].filter(Boolean)
  const more = row.more_games ? ` +${row.more_games}` : ''
  return all.length ? all.join(', ') + more : t('assistant.changes.nothing')
}
/** When it was applied, else proposed. */
const when = (row: ChangeSummary) => row.applied_at ?? row.created_at
const stage = ({ status }: ChangeSummary) =>
  t(status === 'open' ? 'assistant.changes.waiting' : 'assistant.changes.applied')
const source = localSource(
  {
    id: (row: ChangeSummary) => row.id,
    title: names,
    titleKey: 'proposal',
    to: (row) => ({ name: 'assistant-change-set', params: { changeSetId: row.id } }),
    // The first game's stands for all of them.
    cover: ({ games: [game] }) => ({
      src: game?.cover_url ?? null,
      aspect: game?.cover_aspect ?? null,
      frame: null,
      manufacturer: '',
    }),
  },
  () => ({
    proposal: { label: t('assistant.changes.proposal'), text: names },
    status: {
      label: t('fields.status'),
      text: stage,
      group: (row) => ({
        key: row.status,
        label: stage(row),
        order: row.status === 'open' ? 0 : 1,
      }),
    },
    fields: {
      label: t('assistant.changes.fields'),
      text: (row) => row.fields.map((field) => label(field)).join(', '),
    },
    total: {
      label: t('assistant.changes.total'),
      text: ({ total }) => (total ? t('assistant.changes.count', { n: total }, total) : ''),
      cell: ({ total }) => n(total),
      sort: (row) => row.total,
      mono: true,
      numeric: true,
    },
    library: {
      label: t('nav.library'),
      text: (row) => row.library,
      group: ({ library }) => ({ key: library, label: library || t('common.none') }),
    },
    date: {
      label: t('assistant.changes.date'),
      text: (row) => d(new Date(when(row)), 'short'),
      sort: when,
      mono: true,
    },
  }),
)
const browse = useBrowse({
  source,
  entries: sets.data,
  list: 'proposals',
  section: 'status',
  sort: '-date',
  layout: 'list',
  layouts: ['list', 'table'],
  words: (row) => `${source.text('fields', row)} ${row.library}`,
})
const { groups, count, sort, layout, size, columns } = browse
const FIELDS: Partial<Record<Layout, Parameters<typeof source.label>[0][]>> = {
  list: ['total', 'library', 'date', 'fields'],
  table: ['fields', 'library', 'date', 'total'],
}
const status = computed(() => t('assistant.changes.proposals', { n: count.value }, count.value))
</script>

<template>
  <BrowsePage
    :title="t('assistant.changes.title')"
    :count="sets.data.value && count"
    :status="status"
    :error="sets.error.value"
    data-testid="ChangeListView"
  >
    <template #path>{{ t('nav.personal') }}</template>
    <template #controls><BrowseControls :source="source" :browse="browse" /></template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="FIELDS[layout] ?? []"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="sets.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #empty>
        <p v-if="sets.data.value?.length" class="text-sm text-muted-foreground">
          {{ t('browse.nothingFound') }}
        </p>
        <Empty v-else class="mx-auto max-w-lg border" data-testid="change-sets-empty">
          <EmptyHeader>
            <EmptyMedia variant="icon"><ListTodo /></EmptyMedia>
            <EmptyTitle>{{ t('assistant.changes.emptyTitle') }}</EmptyTitle>
            <EmptyDescription>{{ t('assistant.changes.emptyHint') }}</EmptyDescription>
          </EmptyHeader>
        </Empty>
      </template>
    </BrowseCollection>
  </BrowsePage>
</template>
