<script setup lang="ts">
import { Library as LibraryIcon, Plus, Settings, Share2 } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Library } from '@/api/types'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import { localSource } from '@/components/browse/source'
import { useBrowse } from '@/components/browse/useBrowse'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useLibraries } from '../composables/useLibraries'

/** All libraries you're a member of, each leading to itself and its settings. */
const { t, n } = useI18n()
const libraries = useLibraries()
const source = localSource(
  {
    id: (library: Library) => library.id,
    title: (library) => library.name,
    titleKey: 'name',
    to: (library) => ({ name: 'explorer', params: { libraryId: library.id } }),
  },
  () => ({
    name: { label: t('fields.name'), text: (library) => library.name },
    items: {
      label: t('levels.items'),
      text: ({ item_count: items }) => t('common.items', { n: items }, items),
      cell: ({ item_count: items }) => n(items),
      sort: (library) => library.item_count,
      mono: true,
      numeric: true,
    },
    role: {
      label: t('account.users.role'),
      text: ({ role }) => t(`choices.role.${role}`),
      group: ({ role }) => ({ key: role, label: t(`choices.role.${role}`) }),
    },
    owner: {
      label: t('choices.role.owner'),
      // Of one's own there is nothing to say: the role does.
      text: (library) => (library.role === 'owner' ? '' : library.owner),
    },
  }),
)
const browse = useBrowse({
  source,
  entries: libraries.data,
  list: 'libraries',
  layout: 'list',
  columns: 'auto',
  layouts: ['list', 'table'],
  words: (library) => library.owner,
})
const { groups, count, sort, layout, size, columns } = browse
const status = computed(() => t('library.overview.count', { n: count.value }, count.value))
</script>

<template>
  <BrowsePage
    :title="t('nav.libraries')"
    :count="libraries.data.value && count"
    :status="status"
    :error="libraries.error.value"
    data-testid="LibrariesView"
  >
    <template #path>{{ t('nav.manage') }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <Button as-child size="sm">
          <RouterLink :to="{ name: 'home', query: { new: '1' } }" data-testid="library-new">
            <Plus /> {{ t('nav.newLibrary') }}
          </RouterLink>
        </Button>
      </BrowseControls>
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="['items', 'role', 'owner']"
      :layout="layout"
      :size="size"
      :columns="columns"
      actions-class="w-16 sm:w-40"
      :pending="libraries.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #picture>
        <span class="grid size-full place-items-center rounded-md border">
          <LibraryIcon class="size-4" />
        </span>
      </template>
      <template #badge="{ entry }">
        <Badge v-if="entry.public_token" variant="secondary" class="shrink-0">
          <Share2 /> {{ t('library.overview.public') }}
        </Badge>
      </template>
      <template #mark="{ entry, place }">
        <Share2
          v-if="entry.public_token && place === 'table'"
          class="size-3.5 shrink-0 text-muted-foreground"
          :aria-label="t('library.overview.public')"
        />
      </template>
      <template #actions="{ entry }">
        <Button as-child variant="outline" size="sm" class="shrink-0">
          <RouterLink
            :to="{ name: 'library-settings', params: { libraryId: entry.id } }"
            :data-testid="`library-settings-${entry.id}`"
          >
            <Settings /> <span class="max-sm:sr-only">{{ t('nav.settings') }}</span>
          </RouterLink>
        </Button>
      </template>
      <template #empty>
        <p class="text-sm text-muted-foreground">{{ t('browse.nothingFound') }}</p>
      </template>
    </BrowseCollection>
  </BrowsePage>
</template>
