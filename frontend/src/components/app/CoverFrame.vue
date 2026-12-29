<script setup lang="ts">
import { computed } from 'vue'
import { BAR, isLight, logoFilter, type CoverFrame } from '@/lib/coverFrame'

/** The strip or corner itself; all sizes follow the cover's width. */
const props = defineProps<{ frame: CoverFrame }>()
const bar = computed(() => props.frame.shape === 'bar')
const style = computed(() => ({
  background: props.frame.color,
  color: isLight(props.frame.color) ? '#000' : '#fff',
  aspectRatio: bar.value ? String(1 / BAR) : '1',
  width: bar.value ? '100%' : '24%',
  padding: bar.value ? '2% 4%' : '2%',
  // A white strip still ends somewhere on a white page.
  boxShadow: 'inset 0 0 0 1px rgb(0 0 0 / 0.1)',
  containerType: 'inline-size' as const,
}))
/** In shares of the strip's or corner's width. */
const text = computed(() => ({
  fontSize: bar.value ? '7.5cqw' : `${Math.min(34, 130 / props.frame.name.length)}cqw`,
}))
</script>

<template>
  <span
    class="flex shrink-0 items-center overflow-hidden"
    :class="!bar && 'absolute top-0 left-0 justify-center'"
    :style="style"
    :data-frame="frame.shape"
    data-testid="cover-frame"
  >
    <img
      v-if="frame.logo_url"
      :src="frame.logo_url"
      :alt="frame.name"
      class="max-h-full max-w-full object-contain"
      :class="bar && 'h-full'"
      :style="{ filter: logoFilter(frame) }"
    />
    <span v-else class="truncate leading-none font-bold" :style="text">{{ frame.name }}</span>
  </span>
</template>
