<script setup lang="ts">
import type { Platform } from '@/api/types'
import PlatformIcon from './PlatformIcon.vue'

defineProps<{
  platform: Pick<Platform, 'name' | 'short_name' | 'manufacturer'> &
    Partial<Pick<Platform, 'color' | 'icon' | 'icon_url' | 'icon_dark'>>
}>()
</script>

<template>
  <span
    class="inline-flex items-center gap-1.5 rounded-sm border bg-background/80 px-1.5 py-0.5 font-mono text-[11px] leading-none font-medium tracking-tight text-foreground/80"
    :title="platform.name"
  >
    <PlatformIcon
      :platform="platform"
      :class="platform.icon_url || platform.icon ? 'size-3' : 'size-1.5'"
    />
    {{ platform.short_name || platform.name }}
  </span>
</template>
