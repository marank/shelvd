<script setup lang="ts">
import type { Platform } from '@/api/types'
import PlatformBadge from './PlatformBadge.vue'

/** A game's platforms where there is room for one: the first, and how many more. */
defineProps<{ platforms: Platform[] }>()
</script>

<template>
  <span v-if="platforms.length" class="flex gap-1 overflow-hidden whitespace-nowrap">
    <PlatformBadge :platform="platforms[0]!" class="shrink-0" />
    <span
      v-if="platforms.length > 1"
      class="tabular shrink-0 rounded-sm border bg-background/80 px-1 py-0.5 font-mono text-[11px] leading-none text-foreground/80"
      :title="platforms.map((p) => p.name).join(', ')"
      >+{{ platforms.length - 1 }}</span
    >
  </span>
</template>
