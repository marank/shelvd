<script setup lang="ts">
// The game's trailers: stills that come through our server, and YouTube's player in place
// of the one that is tapped – only then does the browser talk to YouTube.
import { Play } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Video } from '@/api/types'
import { playerUrl, stillUrl } from '@/lib/youtube'

const FIRST = 3
const props = defineProps<{ videos: Video[] }>()
const { t } = useI18n()
const all = ref(false)
const shown = computed(() => (all.value ? props.videos : props.videos.slice(0, FIRST)))
const playing = ref('')
const nameOf = (video: Video) => video.name || t('game.videos.unnamed')
/** Without a still (the video may be gone) the tile stays plain. */
const failed = ref<Record<string, boolean>>({})
</script>

<template>
  <div class="@container">
    <ul class="grid grid-cols-2 gap-3 @md:grid-cols-3">
      <li
        v-for="video in shown"
        :key="video.id"
        class="min-w-0 @max-md:first:col-span-full"
        :class="playing === video.id && 'col-span-full'"
        :data-testid="`video-${video.youtube_id}`"
      >
        <!-- YouTube refuses to play without a referrer; elsewhere we send none. -->
        <iframe
          v-if="playing === video.id"
          :src="playerUrl(video.youtube_id)"
          :title="nameOf(video)"
          class="aspect-video w-full rounded-lg border bg-muted"
          allow="autoplay; encrypted-media; fullscreen; picture-in-picture"
          referrerpolicy="strict-origin-when-cross-origin"
        />
        <button
          v-else
          type="button"
          class="relative block aspect-video w-full overflow-hidden rounded-lg border bg-muted"
          :aria-label="t('game.videos.play', { name: nameOf(video) })"
          @click="playing = video.id"
        >
          <img
            v-if="!failed[video.id]"
            :src="stillUrl(video.id)"
            alt=""
            loading="lazy"
            class="size-full object-cover"
            @error="failed[video.id] = true"
          />
          <span class="absolute inset-0 grid place-items-center">
            <span
              class="grid size-9 place-items-center rounded-full bg-background/80 text-foreground"
            >
              <Play class="size-5 fill-current" />
            </span>
          </span>
        </button>
        <p class="mt-1 truncate text-xs text-muted-foreground" :title="nameOf(video)">
          {{ nameOf(video) }}
        </p>
      </li>
    </ul>
    <div class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
      <button
        v-if="videos.length > FIRST"
        type="button"
        class="text-primary hover:underline pointer-coarse:py-2"
        data-testid="videos-more"
        @click="all = !all"
      >
        {{ all ? t('game.fewer') : t('game.videos.all', { n: videos.length }) }}
      </button>
      <span class="text-muted-foreground">{{ t('game.videos.youtube') }}</span>
    </div>
  </div>
</template>
