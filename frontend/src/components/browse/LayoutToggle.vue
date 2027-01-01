<script setup lang="ts" generic="L extends BrowseLayout">
import { Columns2, LayoutGrid, List, ListTree, Sheet } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Toggle } from '@/components/ui/toggle'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import type { BrowseLayout, GridSize } from '@/stores/ui'
import ControlRow from './ControlRow.vue'

/** Grid, list, table or tree – or those of them a page has –, and how large the pictures of the first
 * two are; a page without a grid has no pictures worth a size. */
const { only = ['grid', 'list', 'table'] } = defineProps<{ only?: readonly BrowseLayout[] }>()
const layout = defineModel<L>({ required: true })
const size = defineModel<GridSize>('size', { required: true })
/** A list in several columns, where there is room – never on a phone. */
const columns = defineModel<boolean>('columns', { required: true })
const { t } = useI18n()
const layouts = [
  { value: 'tree', icon: ListTree },
  { value: 'grid', icon: LayoutGrid },
  { value: 'list', icon: List },
  { value: 'table', icon: Sheet },
] as const
const sizes: GridSize[] = ['s', 'm', 'l']
</script>

<template>
  <ControlRow :label="t('browse.layout')">
    <ToggleGroup
      type="single"
      variant="outline"
      size="sm"
      :model-value="layout"
      @update:model-value="(v) => v && (layout = v as L)"
    >
      <ToggleGroupItem
        v-for="l in layouts.filter(({ value }) => only.includes(value))"
        :key="l.value"
        :value="l.value"
        :aria-label="t(`choices.layout.${l.value}`)"
        :data-testid="`layout-${l.value}`"
      >
        <component :is="l.icon" class="size-4" />
      </ToggleGroupItem>
    </ToggleGroup>
  </ControlRow>
  <ControlRow v-if="layout !== 'table' && only.includes('grid')" :label="t('browse.pictureSize')">
    <ToggleGroup
      type="single"
      variant="outline"
      size="sm"
      :aria-label="t('browse.pictureSize')"
      :model-value="size"
      @update:model-value="(v) => v && (size = v as GridSize)"
    >
      <ToggleGroupItem
        v-for="s in sizes"
        :key="s"
        :value="s"
        :aria-label="`${t('browse.pictureSize')} ${s.toUpperCase()}`"
        :data-testid="`cover-size-${s}`"
        class="font-mono text-[11px] uppercase"
      >
        {{ s }}
      </ToggleGroupItem>
    </ToggleGroup>
  </ControlRow>
  <Toggle
    v-if="layout === 'list'"
    v-model="columns"
    variant="outline"
    size="sm"
    class="max-md:hidden"
    :aria-label="t('browse.columns')"
    :title="t('browse.columns')"
    data-testid="list-columns"
  >
    <Columns2 class="size-4" />
  </Toggle>
</template>
