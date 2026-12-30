<script setup lang="ts">
// Several of a few known values: like picking terms, but nothing can be added. The list has
// all of them, ticked where chosen, and stays open for the next. A value we don't know (a
// source may bring one) is a chip that can be removed.
import { computed, nextTick, ref, watch } from 'vue'
import PickedBox from '@/features/works/components/PickedBox.vue'
import SuggestionList from '@/features/works/components/SuggestionList.vue'
import { useListbox } from '@/features/works/composables/useTerms'
import { useChoiceLabel } from '@/lib/itemFields'
import { touchOnly } from '@/lib/viewport'

const props = defineProps<{ id: string; choice: string; known: string[] }>()
const model = defineModel<string[]>({ required: true })
const choiceLabel = useChoiceLabel()
const label = (value: string) => choiceLabel(props.choice, value)
const query = ref('')
const options = computed(() => {
  const typed = query.value.trim().toLowerCase()
  return props.known.filter((value) => label(value).toLowerCase().includes(typed))
})
const { open, active, onKeydown } = useListbox(options, toggle)
watch(query, () => (active.value = 0))

const isPicked = (value: string) => model.value.includes(value)
function toggle(value: string) {
  const at = options.value.indexOf(value)
  model.value = isPicked(value) ? model.value.filter((v) => v !== value) : [...model.value, value]
  if (query.value) query.value = ''
  else active.value = at
}
const remove = (index: number) => (model.value = model.value.filter((_, i) => i !== index))
const listId = computed(() => `${props.id}-suggestions`)
// Near the bottom the list would open out of sight, behind the bar with “save”.
watch(open, async (now) => {
  await nextTick()
  if (now) document.getElementById(listId.value)?.scrollIntoView({ block: 'nearest' })
})
</script>

<template>
  <div class="relative">
    <PickedBox
      :id="id"
      v-model:query="query"
      v-model:open="open"
      :names="model.map(label)"
      :list-id="listId"
      :active-id="options.length ? `${listId}-option-${active}` : undefined"
      :quiet="touchOnly()"
      @remove="remove"
      @keydown="onKeydown"
    />
    <SuggestionList
      v-if="open"
      :id="listId"
      class="scroll-mb-20"
      :options="options"
      :active="active"
      :label="label"
      :is-picked="isPicked"
      @pick="toggle"
      @highlight="(i) => (active = i)"
    />
  </div>
</template>
