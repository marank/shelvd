<script setup lang="ts">
// A release in the tree: its platform's logo with a small disc on its corner, like a
// shortcut's arrow. Without a logo just the disc.
import { Disc3 } from '@lucide/vue'
import type { Platform } from '@/api/types'
import PlatformIcon from '@/components/app/PlatformIcon.vue'

defineProps<{ platform: Platform }>()
</script>

<template>
  <span v-if="platform.icon_url" class="relative size-5 shrink-0">
    <PlatformIcon :platform="platform" class="size-5" />
    <span
      class="absolute -right-1 -bottom-1 rounded-full bg-background p-px text-foreground"
      data-testid="release-disc"
    >
      <Disc3 class="size-3" :stroke-width="2.5" />
    </span>
  </span>
  <Disc3 v-else class="size-5 shrink-0 opacity-70" />
</template>
