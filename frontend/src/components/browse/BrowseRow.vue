<script setup lang="ts" generic="T, K extends string">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import CoverImage from '@/components/app/CoverImage.vue'
import type { GridSize } from '@/stores/ui'
import { linkTo, partsOf, type Source } from './source'

/** An entry of a list or a tree: its picture, title and fields, buttons beside it. */
const props = defineProps<{
  source: Source<T, K>
  entry: T
  fields: readonly K[]
  size: GridSize
  selected?: boolean
}>()
const emit = defineEmits<{ open: [event: MouseEvent] }>()
defineSlots<{
  /** In front of the link. */
  lead?: () => unknown
  /** Instead of a cover: fills the box in front. */
  picture?: (props: { entry: T; place: 'tile' | 'row' }) => unknown
  badge?: (props: { entry: T; size: GridSize }) => unknown
  mark?: (props: { entry: T; place: 'table' | 'row' }) => unknown
  actions?: (props: { entry: T; place: 'tile' | 'row' | 'table' }) => unknown
}>()

const parts = computed(() => partsOf(props.source, props.fields, props.entry))
const line = computed(() => parts.value.map(({ text }) => text).join(' · '))
const side = computed(() => ({ s: 36, m: 60, l: 88 })[props.size])
/** A square the cover is fitted into; without one, upright like most covers are. */
const coverBox = (src: string | null) =>
  src
    ? { width: `${side.value}px` }
    : {
        width: `${(side.value * 5) / 7}px`,
        marginInline: `${side.value / 7}px`,
        aspectRatio: '5 / 7',
      }
const titleSize = computed(
  () =>
    ({
      s: 'truncate text-sm font-medium',
      m: 'line-clamp-2 text-base leading-snug font-semibold',
      l: 'line-clamp-2 text-lg leading-snug font-semibold tracking-tight',
    })[props.size],
)
</script>

<template>
  <div
    :class="($slots.actions || $slots.lead) && 'flex items-center pr-4 hover:bg-accent/50 md:pr-2'"
  >
    <slot name="lead" />
    <component
      :is="source.to ? RouterLink : 'button'"
      v-bind="linkTo(source, entry)"
      data-testid="item-row"
      :data-item-id="source.id(entry)"
      :class="[
        $slots.lead ? 'pl-1' : 'pl-4',
        selected && 'bg-accent',
        // With buttons beside it the whole line lights up, not only the link.
        !$slots.actions && !$slots.lead && 'hover:bg-accent/50',
      ]"
      class="flex w-full min-w-0 items-center gap-3 py-2 pr-4 text-left focus-visible:bg-accent/50 focus-visible:outline-none"
      @click="(event: MouseEvent) => emit('open', event)"
    >
      <CoverImage
        v-if="source.cover"
        fit="box"
        v-bind="source.cover(entry)"
        :title="source.title(entry)"
        class="shrink-0 rounded-sm bg-transparent"
        :style="coverBox(source.cover(entry).src)"
      />
      <span
        v-else
        class="grid shrink-0 grid-cols-1 grid-rows-1"
        :style="{ width: `${side}px`, height: `${side}px` }"
      >
        <slot name="picture" :entry="entry" place="row" />
      </span>
      <span class="grid min-w-0 flex-1" :class="size === 's' ? 'gap-1' : 'gap-2'">
        <span :class="titleSize">{{ source.title(entry) }}</span>
        <span class="flex min-w-0 items-center gap-2">
          <slot name="badge" :entry="entry" :size="size" />
          <span v-if="size !== 'l'" class="truncate text-xs text-muted-foreground">
            {{ line }}
          </span>
        </span>
        <template v-if="size === 'l' && line">
          <span class="truncate text-xs text-muted-foreground sm:hidden">
            {{ line }}
          </span>
          <span class="hidden min-w-0 gap-5 sm:flex" data-testid="row-fields">
            <span v-for="part in parts" :key="part.key" class="min-w-0 text-xs">
              <span
                class="block truncate font-mono text-[10px] tracking-wider text-muted-foreground uppercase"
                >{{ source.label(part.key) }}</span
              >
              <span class="block truncate">{{ part.text }}</span>
            </span>
          </span>
        </template>
      </span>
      <slot v-if="size === 's'" name="mark" :entry="entry" place="row" />
    </component>
    <slot name="actions" :entry="entry" place="row" />
  </div>
</template>
