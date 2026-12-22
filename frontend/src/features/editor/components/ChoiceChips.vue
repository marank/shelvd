<script setup lang="ts">
// Several of a few known values, ticked on and off; values we don't know stay in the row.
import { computed } from 'vue'
import { useChoiceLabel } from '@/lib/itemFields'
import { cn } from '@/lib/utils'

const props = defineProps<{ choice: string; known: string[] }>()
const model = defineModel<string[]>({ required: true })
const label = useChoiceLabel()
const values = computed(() => [
  ...props.known,
  ...model.value.filter((value) => !props.known.includes(value)),
])
function toggle(value: string) {
  model.value = model.value.includes(value)
    ? model.value.filter((v) => v !== value)
    : [...model.value, value]
}
</script>

<template>
  <div class="flex flex-wrap gap-1.5">
    <button
      v-for="value in values"
      :key="value"
      type="button"
      :aria-pressed="model.includes(value)"
      :class="
        cn(
          'min-h-7 rounded-md border px-2 text-xs',
          model.includes(value)
            ? 'border-primary/50 bg-primary/10 text-primary'
            : 'text-muted-foreground hover:bg-muted hover:text-foreground',
        )
      "
      :data-value="value"
      @click="toggle(value)"
    >
      {{ label(choice, value) }}
    </button>
  </div>
</template>
