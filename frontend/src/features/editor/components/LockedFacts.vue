<script setup lang="ts">
// Catalog values somebody may see here but not change.
import { computed } from 'vue'
import type { Release } from '@/api/types'
import DetailFields from '@/components/app/DetailFields.vue'
import { useFieldValue, type ItemFieldKey } from '@/lib/itemFields'

const props = defineProps<{ release: Release; fields: ItemFieldKey[] }>()
const value = useFieldValue()
const entries = computed(() =>
  props.fields
    .map((key) => ({ key, parts: value.parts(key, props.release) }))
    .filter((entry) => entry.parts.length),
)
</script>

<template>
  <DetailFields class="@xl:col-span-2" :entries="entries" />
</template>
