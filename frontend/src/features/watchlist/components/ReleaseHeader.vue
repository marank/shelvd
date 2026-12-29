<script setup lang="ts">
import { coverFrame } from '@/lib/coverFrame'
import CoverImage from '@/components/app/CoverImage.vue'
import ReleaseMeta from '@/components/app/ReleaseMeta.vue'
import ReleaseDate from '@/components/app/ReleaseDate.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import type { Release } from '@/api/types'
import { platformsOf } from '../lib/platforms'

/** The release an edit page is about: cover, title, platform – or all of them – and date (+ actions slot). */
defineProps<{ release: Release; releases?: Release[] }>()
</script>

<template>
  <div class="flex items-center gap-4 py-6" data-testid="release-header">
    <CoverImage
      :aspect="release.cover_aspect"
      :src="release.cover_url"
      :frame="coverFrame(release)"
      :title="release.title"
      :manufacturer="release.platform.manufacturer"
      class="w-16 shrink-0 sm:w-20"
    />
    <div class="min-w-0 flex-1">
      <p class="font-medium">{{ release.title }}</p>
      <p v-if="releases && releases.length > 1" class="mt-1 flex flex-wrap items-center gap-2">
        <PlatformBadge v-for="p in platformsOf({ releases })" :key="p.id" :platform="p" />
      </p>
      <ReleaseMeta v-else :release="release" />
      <div class="mt-2 text-sm">
        <ReleaseDate :release="release" hint />
      </div>
      <!-- Actions about the game itself, e.g. "View game". -->
      <div v-if="$slots.default" class="mt-3 flex flex-wrap gap-2">
        <slot />
      </div>
    </div>
  </div>
</template>
