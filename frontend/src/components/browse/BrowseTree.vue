<script setup lang="ts" generic="T, K extends string">
import { ChevronRight } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { GridSize } from '@/stores/ui'
import BrowseRow from './BrowseRow.vue'
import type { Source, TreeNode } from './source'

/** Entries that lie in one another, as rows that are further in the deeper they are. */
defineOptions({ name: 'BrowseTree' })
const { depth = 0, selectedId = undefined } = defineProps<{
  source: Source<T, K>
  nodes: readonly TreeNode<T>[]
  fields: readonly K[]
  size: GridSize
  selectedId?: string
  depth?: number
}>()
const emit = defineEmits<{ open: [entry: T, event: MouseEvent]; toggle: [id: string] }>()
defineSlots<{
  /** Instead of a cover: fills the box in front. */
  picture?: (props: { entry: T; place: 'tile' | 'row' }) => unknown
  badge?: (props: { entry: T; size: GridSize }) => unknown
  mark?: (props: { entry: T; place: 'table' | 'row' }) => unknown
  actions?: (props: { entry: T; place: 'tile' | 'row' | 'table' }) => unknown
}>()
const { t } = useI18n()
</script>

<template>
  <ul>
    <!-- `data-section`: what glides when something is folded in or out (`slideSections`). -->
    <li
      v-for="{ entry, open, onTheWay, children } in nodes"
      :key="source.id(entry)"
      class="relative"
      :data-section="source.id(entry)"
    >
      <BrowseRow
        :source="source"
        :entry="entry"
        :fields="fields"
        :size="size"
        :selected="source.id(entry) === selectedId"
        class="border-b"
        :class="onTheWay && 'opacity-60'"
        :style="{ paddingLeft: `${0.5 + depth * 1.5}rem` }"
        @open="(event) => emit('open', entry, event)"
      >
        <template #lead>
          <button
            v-if="children.length"
            type="button"
            class="grid size-7 shrink-0 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground pointer-coarse:size-9"
            :aria-expanded="open"
            :aria-label="t('browse.toggleSection', { name: source.title(entry) })"
            data-testid="tree-toggle"
            @click="emit('toggle', source.id(entry))"
          >
            <ChevronRight class="size-4 transition-transform" :class="open && 'rotate-90'" />
          </button>
          <span v-else class="size-7 shrink-0 pointer-coarse:size-9" />
        </template>
        <template v-if="$slots.picture" #picture="slot"
          ><slot name="picture" v-bind="slot"
        /></template>
        <template v-if="$slots.badge" #badge="slot"><slot name="badge" v-bind="slot" /></template>
        <template v-if="$slots.mark" #mark="slot"><slot name="mark" v-bind="slot" /></template>
        <template v-if="$slots.actions" #actions="slot"
          ><slot name="actions" v-bind="slot"
        /></template>
      </BrowseRow>
      <Transition enter-active-class="fold-in" leave-active-class="fold-away">
        <BrowseTree
          v-if="children.length && open"
          :source="source"
          :nodes="children"
          :fields="fields"
          :size="size"
          :selected-id="selectedId"
          :depth="depth + 1"
          @open="(inner, event) => emit('open', inner, event)"
          @toggle="(id) => emit('toggle', id)"
        >
          <template v-if="$slots.picture" #picture="slot"
            ><slot name="picture" v-bind="slot"
          /></template>
          <template v-if="$slots.badge" #badge="slot"><slot name="badge" v-bind="slot" /></template>
          <template v-if="$slots.mark" #mark="slot"><slot name="mark" v-bind="slot" /></template>
          <template v-if="$slots.actions" #actions="slot"
            ><slot name="actions" v-bind="slot"
          /></template>
        </BrowseTree>
      </Transition>
    </li>
  </ul>
</template>
