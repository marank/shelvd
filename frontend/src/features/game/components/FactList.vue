<script setup lang="ts">
// A copy's facts, each an icon and its value; the field's name is the tooltip.
import { useFieldLabel } from '@/lib/itemFields'
import type { useCopyFacts } from '../composables/useCopyFacts'

defineProps<{ facts: ReturnType<ReturnType<typeof useCopyFacts>> }>()
const label = useFieldLabel()
</script>

<template>
  <ul class="gap-x-4 gap-y-1.5 text-sm">
    <li
      v-for="fact in facts"
      :key="fact.field"
      class="flex min-w-0 items-start gap-2"
      :title="label(fact.field)"
      :data-field="fact.field"
    >
      <component :is="fact.icon" class="mt-0.5 size-4 shrink-0 text-muted-foreground" />
      <span class="sr-only">{{ label(fact.field) }}:</span>
      <span class="min-w-0 break-words">{{ fact.text }}</span>
    </li>
  </ul>
</template>
