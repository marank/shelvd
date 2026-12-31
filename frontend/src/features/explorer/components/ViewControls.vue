<script setup lang="ts">
import { PanelRight } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import type { GroupField } from '@/api/types'
import LayoutToggle from '@/components/browse/LayoutToggle.vue'
import SectionPicker from '@/components/browse/SectionPicker.vue'
import { useFieldLabel, type SortLevel, type ViewFields } from '@/lib/itemFields'
import type { GridSize, Layout } from '@/stores/ui'
import FieldsDialog from './FieldsDialog.vue'
import SortDialog from './SortDialog.vue'
import { SECTION_FIELDS } from '../composables/useExplorerState'

defineProps<{
  sort: SortLevel[]
  layout: Layout
  size: GridSize
  columns: boolean
  section: GroupField | ''
  /** Whether all sections are folded in; null without sections. */
  allCollapsed: boolean | null
  detailPane: boolean
  fields: ViewFields
}>()
const emit = defineEmits<{
  sort: [levels: SortLevel[]]
  layout: [value: Layout]
  size: [value: GridSize]
  columns: [value: boolean]
  detailPane: [value: boolean]
  fields: [value: ViewFields]
  section: [value: GroupField | '']
  toggleAll: []
}>()
const { t } = useI18n()
const label = useFieldLabel()
</script>

<template>
  <div class="flex flex-wrap items-center gap-1.5">
    <FieldsDialog
      :model-value="fields"
      :initial="layout"
      @update:model-value="emit('fields', $event)"
    />
    <SortDialog :model-value="sort" @update:model-value="emit('sort', $event)" />
    <SectionPicker
      :model-value="section"
      :fields="SECTION_FIELDS"
      :label="label"
      :all-collapsed="allCollapsed"
      @update:model-value="emit('section', $event)"
      @toggle-all="emit('toggleAll')"
    />
    <LayoutToggle
      :model-value="layout"
      :size="size"
      :columns="columns"
      @update:model-value="emit('layout', $event)"
      @update:size="emit('size', $event)"
      @update:columns="emit('columns', $event)"
    />
    <Button
      variant="outline"
      size="icon-sm"
      class="hidden lg:inline-flex"
      :class="detailPane && 'border-primary bg-primary/10 text-primary'"
      :aria-label="t('explorer.detailPane')"
      :title="t('explorer.detailPane')"
      :aria-pressed="detailPane"
      data-testid="toggle-detail-pane"
      @click="emit('detailPane', !detailPane)"
    >
      <PanelRight class="size-4" />
    </Button>
  </div>
</template>
