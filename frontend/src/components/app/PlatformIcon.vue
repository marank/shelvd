<script setup lang="ts">
import { Gamepad2 } from '@lucide/vue'
import { computed } from 'vue'
import { platformColor } from '@/lib/labels'
import { PLATFORM_ICONS } from '@/lib/platformIcons'
import type { Platform } from '@/api/types'

/** A platform's picture alone: its uploaded icon, else its built-in symbol in its colour. */
const props = defineProps<{
  platform: Pick<Platform, 'manufacturer'> &
    Partial<Pick<Platform, 'color' | 'icon' | 'icon_url' | 'icon_dark'>>
  /** Without either: a small dot, or a gamepad where there is room for a picture. */
  fallback?: 'dot' | 'symbol'
}>()
const color = computed(() => platformColor(props.platform))
const symbol = computed(
  () =>
    PLATFORM_ICONS[props.platform.icon ?? ''] ??
    (props.fallback === 'symbol' ? Gamepad2 : undefined),
)
</script>

<template>
  <img
    v-if="platform.icon_url"
    :src="platform.icon_url"
    alt=""
    class="shrink-0 object-contain"
    :class="platform.icon_dark && 'dark:invert'"
    data-testid="platform-icon"
  />
  <component
    :is="symbol"
    v-else-if="symbol"
    class="shrink-0"
    :style="{ color }"
    aria-hidden="true"
    data-testid="platform-symbol"
  />
  <span v-else class="grid shrink-0 place-items-center">
    <span class="size-1.5 rounded-full" :style="{ backgroundColor: color }" />
  </span>
</template>
