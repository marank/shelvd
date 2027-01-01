<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import PlatformBadges from '@/components/app/PlatformBadges.vue'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import { openCatalog } from '@/features/library/composables/useCurrentLibrary'
import { useUiStore, type Layout } from '@/stores/ui'
import { useCatalogGames, useGameSource } from '../composables/useGameSource'

/** Every game of the catalog, whoever has it: what the catalog opens with. */
const { t } = useI18n()
const ui = useUiStore()
openCatalog()
const games = useCatalogGames()
const source = useGameSource()
const browse = useBrowse({
  source,
  entries: games.data,
  list: 'games',
  sizes: { list: 'm' },
  columns: 'auto',
  words: (game) =>
    [...game.platforms.flatMap((p) => [p.name, p.short_name]), ...game.developers]
      .concat(game.genres, game.series)
      .join(' '),
})
const { groups, count, sort, section, layout, size, columns } = browse
type Key = Parameters<typeof source.label>[0]
const FIELDS: Record<Layout, Key[]> = {
  grid: ['year'],
  list: ['year', 'developers'],
  table: ['platforms', 'year', 'developers', 'genres', 'series'],
}
const fields = computed(() => FIELDS[layout.value].filter((key) => key !== section.value))
const status = computed(() => t('common.games', { n: count.value }, count.value))
</script>

<template>
  <BrowsePage
    :title="t('terms.games')"
    :count="games.data.value && count"
    :status="status"
    :error="games.error.value"
    data-testid="GamesView"
  >
    <template #path>{{ t('nav.catalog') }}</template>
    <template #controls><BrowseControls :source="source" :browse="browse" /></template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="fields"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="games.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #overlay="{ entry }">
        <PlatformBadges
          v-if="ui.coverBadges"
          :platforms="entry.platforms"
          class="absolute right-1 bottom-1 left-1"
        />
      </template>
      <template #badge="{ entry }">
        <PlatformBadges :platforms="entry.platforms" class="shrink-0" />
      </template>
      <template #empty>
        <p class="text-sm text-muted-foreground" data-testid="no-games">{{ t('terms.none') }}</p>
      </template>
    </BrowseCollection>
  </BrowsePage>
</template>
