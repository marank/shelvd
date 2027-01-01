<script setup lang="ts">
import { Columns3, PanelRight } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import type { GroupField } from '@/api/types'
import ControlRow from '@/components/browse/ControlRow.vue'
import { useDrawer } from '@/components/browse/drawer'
import LayoutToggle from '@/components/browse/LayoutToggle.vue'
import SectionPicker from '@/components/browse/SectionPicker.vue'
import { useFieldLabel, type SortLevel, type ViewFields } from '@/lib/itemFields'
import type { GridSize, Layout, ListColumns } from '@/stores/ui'
import FieldsDialog from './FieldsDialog.vue'
import SortDialog from './SortDialog.vue'
import { SECTION_FIELDS } from '../composables/useExplorerState'

defineProps<{
  sort: SortLevel[]
  layout: Layout
  size: GridSize
  columns: ListColumns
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
  columns: [value: ListColumns]
  detailPane: [value: boolean]
  fields: [value: ViewFields]
  section: [value: GroupField | '']
  toggleAll: []
}>()
const { t } = useI18n()
const label = useFieldLabel()
const drawer = useDrawer()
</script>

<template>
  <div :class="drawer ? 'contents' : 'flex flex-wrap items-center gap-1.5'">
    <ControlRow :label="t('explorer.fieldsButton')">
      <FieldsDialog
        :model-value="fields"
        :initial="layout"
        @update:model-value="emit('fields', $event)"
      >
        <template v-if="drawer" #default>
          <Button variant="outline" size="sm" class="h-8 gap-1 text-xs" data-testid="fields-button">
            <Columns3 class="size-4" /> {{ t('explorer.chooseFields') }}
          </Button>
        </template>
      </FieldsDialog>
    </ControlRow>
    <ControlRow :label="t('browse.sort')">
      <SortDialog :model-value="sort" @update:model-value="emit('sort', $event)" />
    </ControlRow>
    <ControlRow :label="t('browse.sections')">
      <SectionPicker
        :model-value="section"
        :fields="SECTION_FIELDS"
        :label="label"
        :all-collapsed="allCollapsed"
        @update:model-value="emit('section', $event)"
        @toggle-all="emit('toggleAll')"
      />
    </ControlRow>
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
