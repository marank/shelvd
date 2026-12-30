<script setup lang="ts">
// How much you liked the game, saved as it is tapped. It is the game's – the same for every
// edition and platform – and yours alone.
import { useI18n } from 'vue-i18n'
import { usePlayRating } from '../composables/usePlayRating'
import RatingInput from './RatingInput.vue'

const props = defineProps<{ workId: string }>()
const { t } = useI18n()
const { rating, save } = usePlayRating(() => props.workId)
</script>

<template>
  <div
    class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-lg border bg-card px-4 py-2.5"
    data-testid="play-rating"
  >
    <span class="min-w-0 flex-1 text-sm">{{ t('game.play.rating') }}</span>
    <RatingInput
      :model-value="rating.data.value ?? null"
      :disabled="save.isPending.value"
      :picked="save.data.value"
      @update:model-value="(value) => save.mutate(value)"
    />
  </div>
</template>
