<script setup lang="ts">
// How much you liked the game, saved as it is tapped. It is the game's – the same for every
// edition and platform – and yours alone.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useWorkRating } from '../composables/useWorkRating'
import RatingInput from './RatingInput.vue'

/** `compact`: in a narrow card that says what it is, just the stars. */
const props = defineProps<{ workId: string; compact?: boolean }>()
const { t } = useI18n()
const { rating, save } = useWorkRating(() => props.workId)
/** What was tapped shows at once. */
const shown = computed(() =>
  save.isPending.value ? (save.variables.value ?? null) : (rating.data.value ?? null),
)
</script>

<template>
  <div
    :class="
      compact
        ? 'mb-3'
        : 'mb-3 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-lg border bg-card px-4 py-2.5'
    "
    data-testid="play-rating"
  >
    <span v-if="!compact" class="min-w-0 flex-1 text-sm">{{ t('game.play.rating') }}</span>
    <RatingInput
      :model-value="shown"
      :disabled="save.isPending.value"
      :picked="save.data.value"
      @update:model-value="(value) => save.mutate(value)"
    />
  </div>
</template>
