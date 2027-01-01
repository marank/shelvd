<script setup lang="ts">
// The person's own in the explorer's column: how they liked the game and how far they are,
// changed right there.
import { Gamepad2 } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { Platform } from '@/api/types'
import PlayRating from './PlayRating.vue'
import PlayStates from './PlayStates.vue'

/** `platform`: the copy's; others show once they have a status. */
defineProps<{ workId: string; platform: Platform }>()
const { t } = useI18n()
</script>

<template>
  <section class="rounded-lg border bg-card p-4" data-testid="play-quick">
    <h2 class="mb-2 flex items-center gap-2 text-sm font-semibold">
      <Gamepad2 class="size-4 text-muted-foreground" /> {{ t('game.play.title') }}
    </h2>
    <PlayRating :work-id="workId" compact />
    <PlayStates :work-id="workId" :shown="[platform]" :all="[]" compact />
  </section>
</template>
