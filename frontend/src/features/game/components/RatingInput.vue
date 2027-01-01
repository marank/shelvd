<script setup lang="ts">
// Ten stars: one tap rates, a tap on the rating takes it back. Under the mouse they show what
// a click would give, the number beside them too.
import { Star } from '@lucide/vue'
import { computed, ref } from 'vue'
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
const hovered = ref<number | null>(null)
const shown = computed(() => hovered.value ?? model.value ?? 0)

/** A finger doesn't hover: what it tapped last would stay lit. */
const hover = (event: PointerEvent, value: number) => {
  if (event.pointerType === 'mouse') hovered.value = value
}
function rate(value: number) {
  hovered.value = null
  model.value = model.value === value ? null : value
}
</script>

<template>
  <div
    :class="cn('flex min-w-0 items-center gap-3 pointer-coarse:w-full', field && 'w-full max-w-md')"
    role="group"
    :aria-label="t('game.play.rating')"
  >
    <div :class="cn('flex min-w-0 flex-1', field && 'h-9')" @pointerleave="hovered = null">
      <button
        v-for="value in 10"
        :key="value"
        type="button"
        class="flex h-8 w-7 min-w-0 shrink items-center justify-center rounded-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/50 pointer-coarse:h-10 pointer-coarse:flex-1"
        :class="[field && 'h-9 flex-1', picked === value && model === value && 'pop']"
        :aria-pressed="model === value"
        :aria-label="t('game.play.rate', { value })"
        :title="model === value ? t('game.play.unrate') : undefined"
        :disabled="disabled"
        data-testid="play-rate"
        @pointerenter="hover($event, value)"
        @click="rate(value)"
      >
        <Star
          class="size-5 max-w-full transition-colors"
          :class="
            value <= shown
              ? ['fill-current text-warning', hovered !== null && 'opacity-70']
              : 'text-muted-foreground/40'
          "
        />
      </button>
    </div>
    <span class="tabular w-11 shrink-0 text-right font-mono" aria-hidden="true">
      <span
        class="text-lg font-semibold"
        :class="!shown && 'text-muted-foreground/40'"
        data-testid="play-rate-shown"
        >{{ shown || '–' }}</span><span class="text-[11px] text-muted-foreground">/10</span>
    </span>
  </div>
</template>
