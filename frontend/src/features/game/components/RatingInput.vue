<script setup lang="ts">
// 1–10: one tap rates, a tap on the rating takes it back.
import { useI18n } from 'vue-i18n'
import { cn } from '@/lib/utils'

defineProps<{
  disabled?: boolean
  /** The one just picked: it pops. */
  picked?: number | null
  /** As high as the inputs around it and as wide as there is room. */
  field?: boolean
}>()
const model = defineModel<number | null>({ required: true })
const { t } = useI18n()
</script>

<template>
  <div
    :class="cn('flex gap-1 pointer-coarse:w-full', field && 'w-full max-w-md')"
    role="group"
    :aria-label="t('game.play.rating')"
  >
    <button
      v-for="value in 10"
      :key="value"
      type="button"
      :class="
        cn(
          'tabular size-7 rounded-md border font-mono text-xs transition-colors hover:bg-accent disabled:opacity-50 pointer-coarse:h-9 pointer-coarse:w-auto pointer-coarse:flex-1',
          field && 'h-9 w-auto flex-1 pointer-coarse:h-10',
          model === value
            ? 'border-foreground bg-foreground text-background hover:bg-foreground'
            : (model ?? 0) > value
              ? 'bg-muted'
              : 'text-muted-foreground',
          picked === value && 'pop',
        )
      "
      :aria-pressed="model === value"
      :aria-label="t('game.play.rate', { value })"
      :disabled="disabled"
      data-testid="play-rate"
      @click="model = model === value ? null : value"
    >
      {{ value }}
    </button>
  </div>
</template>
