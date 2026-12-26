<script setup lang="ts">
// How much you liked the game, 1–10: one tap rates it, a tap on your rating takes it back.
// It is the game's – the same for every edition and platform – and yours alone.
import { useI18n } from 'vue-i18n'
import { usePlayRating } from '../composables/usePlayRating'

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
    <div class="flex gap-1 pointer-coarse:w-full" role="group" :aria-label="t('game.play.rating')">
      <button
        v-for="value in 10"
        :key="value"
        type="button"
        class="tabular size-7 rounded-md border pointer-coarse:h-9 pointer-coarse:w-auto pointer-coarse:flex-1 font-mono text-xs transition-colors hover:bg-accent disabled:opacity-50"
        :class="[
          rating.data.value === value
            ? 'border-foreground bg-foreground text-background hover:bg-foreground'
            : (rating.data.value ?? 0) > value
              ? 'bg-muted'
              : 'text-muted-foreground',
          save.data.value === value && 'pop',
        ]"
        :aria-pressed="rating.data.value === value"
        :aria-label="t('game.play.rate', { value })"
        :disabled="save.isPending.value"
        data-testid="play-rate"
        @click="save.mutate(rating.data.value === value ? null : value)"
      >
        {{ value }}
      </button>
    </div>
  </div>
</template>
