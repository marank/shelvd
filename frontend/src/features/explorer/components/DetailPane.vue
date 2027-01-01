<script setup lang="ts">
import { defineAsyncComponent } from 'vue'
import { useI18n } from 'vue-i18n'
import ResizeHandle from '@/components/app/ResizeHandle.vue'
import { useItem } from '@/features/items/composables/useItem'
import type { ItemFieldKey } from '@/lib/itemFields'
import { DETAIL_DEFAULT, useUiStore } from '@/stores/ui'
import ColumnPlaceholder from './ColumnPlaceholder.vue'

/** Beside the explorer's items, below the page's head: the selected copy, resizable. It
 * stays as long as the head's button is on; with nothing selected it says so. */
// Only needed once a copy is selected: not part of the first load.
const CopyColumn = defineAsyncComponent(() => import('./CopyColumn.vue'))
const props = defineProps<{ libraryId: string; itemId?: string; fields?: ItemFieldKey[] }>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const ui = useUiStore()
const item = useItem(
  () => props.libraryId,
  () => props.itemId,
)
</script>

<template>
  <aside
    class="relative flex min-h-0 shrink-0 flex-col border-l bg-background"
    :style="{ '--pane-width': `${ui.detailWidth}px`, width: 'var(--pane-width)' }"
    data-testid="detail-pane"
    :aria-label="t('works.details')"
  >
    <ResizeHandle
      v-model="ui.detailWidth"
      edge="left"
      :min="340"
      :max="900"
      :default-width="DETAIL_DEFAULT"
      :label="t('layout.resizeDetails')"
    />
    <!-- One game fades into the next: both lie on top of each other for a moment. -->
    <div class="relative min-h-0 flex-1 overflow-hidden">
      <Transition name="swap">
        <div :key="itemId ?? 'empty'" class="absolute inset-0 overflow-y-auto p-4">
          <ColumnPlaceholder v-if="!itemId || item.isError.value" />
          <CopyColumn
            v-else-if="item.data.value"
            :library-id="libraryId"
            :item="item.data.value"
            :fields="fields"
            @close="emit('close')"
          />
          <ColumnPlaceholder v-else loading />
        </div>
      </Transition>
    </div>
  </aside>
</template>
