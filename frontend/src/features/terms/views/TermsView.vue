<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import type { Layout } from '@/stores/ui'
import TermMark from '../components/TermMark.vue'
import { useTermList } from '../composables/useTermPages'
import { useTermRoute } from '../composables/useTermRoute'
import { useTermSource } from '../composables/useTermSource'

/** The companies, genres, franchises or series of the library's copies – or all there are in
 * the catalog –, by initial. */
const { t } = useI18n()
const { kind } = useTermRoute()
const { library, scope } = useCurrentLibrary()
const terms = useTermList(kind, scope)
const source = useTermSource(kind, () => !!scope.value)
const browse = useBrowse({
  source,
  entries: terms.data,
  list: kind,
  // Genres are few and have no pictures; of the others only companies often have one.
  section: () => (kind.value === 'genres' ? '' : 'name'),
  layout: () => (kind.value === 'companies' ? 'grid' : 'list'),
  sizes: { grid: 's' },
  columns: 'auto',
})
const { groups, count, sort, layout, size, columns } = browse
type Key = Parameters<typeof source.label>[0]
const fields = computed((): Key[] => {
  const facts: Key[] = kind.value === 'companies' ? ['country', 'founded'] : []
  const shown: Record<Layout, Key[]> = {
    grid: facts.length ? facts : ['uses'],
    list: [...facts, 'uses', ...(kind.value === 'genres' ? (['about'] as const) : [])],
    table: [...(facts.length ? facts : (['about'] as const)), 'uses'],
  }
  return shown[layout.value]
})
const status = computed(() => t('terms.count', { n: count.value }, count.value))
</script>

<template>
  <BrowsePage
    :title="t(`terms.${kind}.title`)"
    :count="terms.data.value && count"
    :status="status"
    :error="terms.error.value"
    data-testid="TermsView"
  >
    <template #path>{{ library?.name ?? t('nav.catalog') }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse" />
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="fields"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="terms.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #picture="{ entry }">
        <TermMark
          :name="entry.name"
          :image-url="entry.image_url"
          :tone="entry.image_tone"
          class="size-full"
        />
      </template>
      <template #empty>
        <p class="text-sm text-muted-foreground" data-testid="no-terms">{{ t('terms.none') }}</p>
      </template>
    </BrowseCollection>
  </BrowsePage>
</template>
