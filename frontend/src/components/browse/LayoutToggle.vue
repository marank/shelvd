<script setup lang="ts" generic="L extends BrowseLayout">
import { Columns2, LayoutGrid, List, ListTree, Sheet } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { LIST_COLUMNS, type BrowseLayout, type GridSize, type ListColumns } from '@/stores/ui'
import ControlRow from './ControlRow.vue'
import { useDrawer } from './drawer'

/** Grid, list, table or tree – or those of them a page has –, and how large the pictures of the first
 * two are; a page without a grid has no pictures worth a size. */
const { only = ['grid', 'list', 'table'] } = defineProps<{ only?: readonly BrowseLayout[] }>()
const layout = defineModel<L>({ required: true })
const size = defineModel<GridSize>('size', { required: true })
/** How many columns a list has; nothing to pick on a phone, where it is one. */
const columns = defineModel<ListColumns>('columns', { required: true })
const { t } = useI18n()
const drawer = useDrawer()
const columnsLabel = (n: ListColumns) => (n === 'auto' ? t('browse.columnsAuto') : String(n))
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
  <DropdownMenu v-if="layout === 'list' && !drawer">
    <DropdownMenuTrigger as-child>
      <Button
        variant="outline"
        size="sm"
        class="h-8 gap-1 text-xs"
        :aria-label="`${t('browse.columns')}: ${columnsLabel(columns)}`"
        :title="t('browse.columns')"
        data-testid="list-columns"
      >
        <Columns2 class="size-4" />
        {{ columns === 'auto' ? t('browse.columnsAutoShort') : columns }}
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" class="w-40">
      <DropdownMenuRadioGroup
        :model-value="String(columns)"
        @update:model-value="
          (v) => (columns = LIST_COLUMNS.find((n) => String(n) === v) ?? columns)
        "
      >
        <DropdownMenuRadioItem
          v-for="n in LIST_COLUMNS"
          :key="n"
          :value="String(n)"
          :data-testid="`list-columns-${n}`"
        >
          {{ columnsLabel(n) }}
        </DropdownMenuRadioItem>
      </DropdownMenuRadioGroup>
    </DropdownMenuContent>
  </DropdownMenu>
</template>
