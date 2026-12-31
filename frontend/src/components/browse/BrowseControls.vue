<script setup lang="ts" generic="T, K extends string, L extends BrowseLayout">
import {
  ArrowDownWideNarrow,
  ArrowUpNarrowWide,
  ChevronsDownUp,
  ChevronsUpDown,
  RotateCcw,
  Search,
} from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Input } from '@/components/ui/input'
import { keyboard } from '@/lib/keyboard'
import type { BrowseLayout } from '@/stores/ui'
import LayoutToggle from './LayoutToggle.vue'
import SectionPicker from './SectionPicker.vue'
import { fieldKeys, type LocalSource } from './source'
import type { useBrowse } from './useBrowse'

/** What changes the view of a list that is all in the browser: search, sort, sections and
 * layout – in the order the library has them. What only one page has goes into the slot. */
const props = defineProps<{
  source: LocalSource<T, K>
  browse: ReturnType<typeof useBrowse<T, K, L>>
}>()
const { t } = useI18n()
const keys = computed(() => fieldKeys(props.source))
const sections = computed(() => keys.value.filter((key) => props.source.fields()[key].group))
const sectionLabel = (key: K) => props.source.fields()[key].groupLabel ?? props.source.label(key)
const find = computed({
  get: () => props.browse.find.value,
  set: props.browse.setFind,
})
const sort = computed(() => props.browse.sort.value)
const { layout, size, columns } = props.browse
const foldLabel = computed(() =>
  t(props.browse.allCollapsed.value ? 'browse.expandAll' : 'browse.collapseAll'),
)
</script>

<template>
  <div class="flex flex-wrap items-center gap-1.5">
    <label class="relative flex items-center max-sm:w-full">
      <Search class="pointer-events-none absolute left-2.5 size-4 text-muted-foreground" />
      <span class="sr-only">{{ t('actions.search') }}</span>
      <Input
        v-bind="keyboard.search"
        v-model="find"
        class="h-8 pl-8 sm:w-44"
        :placeholder="t('actions.search')"
        data-testid="browse-find"
      />
    </label>
    <DropdownMenu>
      <DropdownMenuTrigger as-child>
        <Button
          variant="outline"
          size="sm"
          class="h-8 max-w-56 gap-1 text-xs"
          data-testid="sort-button"
          :aria-label="t('browse.sort')"
          :title="t('browse.sort')"
        >
          <ArrowDownWideNarrow v-if="sort.desc" class="size-4" />
          <ArrowUpNarrowWide v-else class="size-4" />
          <span class="truncate">{{ source.label(sort.key) }}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" class="w-56">
        <DropdownMenuRadioGroup
          :model-value="sort.key"
          @update:model-value="(key) => browse.setSort({ key: key as K, desc: sort.desc })"
        >
          <DropdownMenuRadioItem
            v-for="key in keys"
            :key="key"
            :value="key"
            :data-testid="`sort-${key}`"
          >
            {{ source.label(key) }}
          </DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuRadioGroup
          :model-value="sort.desc ? 'desc' : 'asc'"
          @update:model-value="(way) => browse.setSort({ key: sort.key, desc: way === 'desc' })"
        >
          <DropdownMenuRadioItem value="asc" data-testid="sort-asc">
            {{ t('browse.ascending') }}
          </DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="desc" data-testid="sort-desc">
            {{ t('browse.descending') }}
          </DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
    <!-- A tree is split up by itself. -->
    <Button
      v-if="layout === 'tree' && browse.allCollapsed.value !== null"
      variant="outline"
      size="icon-sm"
      :aria-label="foldLabel"
      :title="foldLabel"
      data-testid="toggle-all"
      @click="browse.toggleAll()"
    >
      <ChevronsUpDown v-if="browse.allCollapsed.value" />
      <ChevronsDownUp v-else />
    </Button>
    <SectionPicker
      v-if="layout !== 'tree' && sections.length"
      :model-value="browse.section.value"
      :fields="[sections]"
      :label="sectionLabel"
      :all-collapsed="browse.allCollapsed.value"
      @update:model-value="browse.setSection"
      @toggle-all="browse.toggleAll()"
    />
    <LayoutToggle
      v-model="layout"
      v-model:size="size"
      v-model:columns="columns"
      :only="browse.layouts"
    />
    <Button
      v-if="!browse.isUsual.value"
      variant="outline"
      size="icon-sm"
      :aria-label="t('browse.reset')"
      :title="t('browse.reset')"
      data-testid="browse-reset"
      @click="browse.reset()"
    >
      <RotateCcw />
    </Button>
    <slot />
  </div>
</template>
