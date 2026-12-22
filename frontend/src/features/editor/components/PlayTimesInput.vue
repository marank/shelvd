<script setup lang="ts">
// How long the game takes, entered by hand: hours for the story, with extras, everything.
import { useI18n } from 'vue-i18n'
import { Input } from '@/components/ui/input'
import type { PlayTimesForm } from '../fields'

const KEYS = ['main', 'extra', 'complete'] as const
const model = defineModel<PlayTimesForm>({ required: true })
const { t } = useI18n()
const set = (key: (typeof KEYS)[number], value: string | number) => {
  model.value = { ...model.value, [key]: value }
}
</script>

<template>
  <div class="grid grid-cols-3 gap-2">
    <label v-for="key in KEYS" :key="key" class="grid gap-1 text-xs text-muted-foreground">
      {{ t(`works.playTimes.${key}`) }}
      <Input
        :id="key === 'main' ? 'work-play_times' : undefined"
        :model-value="model[key]"
        type="number"
        min="0"
        step="0.5"
        inputmode="decimal"
        :data-testid="`play-time-${key}`"
        @update:model-value="set(key, $event)"
      />
    </label>
  </div>
</template>
