<script setup lang="ts">
import { ChevronRight } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { BrowseLayout, GridSize } from '@/stores/ui'
import type { Heading } from './source'

/** Heads a section and folds it in and out. It stays at the top while its entries scroll by,
 * one inside another section (`inner`) right below that one's. */
const props = defineProps<{
  heading: Heading
  open: boolean
  inner?: boolean
  layout: BrowseLayout
  size: GridSize
}>()
const emit = defineEmits<{ toggle: [] }>()
const { t, n } = useI18n()

/** In the list it grows with the rows, or their titles would outdo it. */
const textSize = computed(() => {
  const step = props.layout === 'list' ? { s: 0, m: 1, l: 2 }[props.size] : 0
  return (props.inner ? ['text-base', 'text-lg', 'text-xl'] : ['text-lg', 'text-xl', 'text-2xl'])[
    step
  ]
})
</script>

<template>
  <!-- An outer one's shadow covers the list's top padding above it once it's stuck; its height
       is where an inner one stops. -->
  <component
    :is="inner ? 'h4' : 'h3'"
    class="sticky -mx-1 bg-background"
    :class="
      inner
        ? 'top-11 z-15 mb-1'
        : 'top-0 z-20 mb-4 h-11 border-b shadow-[0_-1rem_0_var(--background)]'
    "
  >
    <button
      type="button"
      class="flex w-full min-w-0 items-center gap-2 rounded-md pr-1 text-left hover:bg-muted/60 focus-visible:bg-muted/60 focus-visible:outline-none"
      :class="inner ? 'py-1.5 pl-4' : 'h-full pl-1'"
      :aria-expanded="open"
      :aria-label="t('browse.toggleSection', { name: heading.label })"
      data-testid="section-header"
      @click="emit('toggle')"
    >
      <ChevronRight
        class="shrink-0 text-muted-foreground transition-transform"
        :class="[open && 'rotate-90', inner ? 'size-4' : 'size-5']"
      />
      <span
        class="min-w-0 truncate tracking-tight"
        :class="[textSize, inner ? 'font-semibold' : 'font-bold']"
      >
        {{ heading.label }}
      </span>
      <span
        class="tabular shrink-0 font-mono text-[11px] text-muted-foreground"
        :class="!inner && 'rounded-full bg-muted px-2 py-0.5'"
      >
        {{ n(heading.count) }}
      </span>
      <span
        v-if="heading.note"
        class="tabular ml-auto shrink-0 font-mono text-[11px] text-muted-foreground"
      >
        {{ heading.note }}
      </span>
    </button>
  </component>
</template>
