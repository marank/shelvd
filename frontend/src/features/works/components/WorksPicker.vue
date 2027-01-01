<script setup lang="ts">
// Picks games of the catalog, as chips like terms: what a remake is based on, what a
// collection contains. Only games there are; `multiple` allows several, in their order.
import { computed, ref } from 'vue'
import type { PickedWork } from '../composables/pickedWork'
import { useWorkSearch } from '../composables/useMerge'
import { useListbox } from '../composables/useTerms'
import PickedBox from './PickedBox.vue'
import SuggestionList from './SuggestionList.vue'

const props = defineProps<{ id: string; multiple?: boolean; exclude: string }>()
const picked = defineModel<PickedWork[]>({ required: true })
const query = ref('')
const results = useWorkSearch(query, () => props.exclude)
type Option = NonNullable<typeof results.data.value>[number]
const options = computed<Option[]>(() =>
  (results.data.value ?? []).filter((game) => !picked.value.some((p) => p.id === game.id)),
)
const { open, active, onKeydown } = useListbox(options, pick)
const listId = computed(() => `${props.id}-suggestions`)

function pick({ id, title }: Option) {
  picked.value = props.multiple ? [...picked.value, { id, title }] : [{ id, title }]
  query.value = ''
  active.value = 0
  open.value = false
}
const label = (game: Option) => [game.title, game.platforms.join(', ')].filter(Boolean).join(' · ')
</script>

<template>
  <div class="relative">
    <PickedBox
      :id="id"
      v-model:query="query"
      v-model:open="open"
      :names="picked.map((game) => game.title)"
      :list-id="listId"
      :active-id="options.length ? `${listId}-option-${active}` : undefined"
      @remove="(index) => (picked = picked.filter((_, i) => i !== index))"
      @keydown="onKeydown"
    />
    <SuggestionList
      v-if="open && query.trim().length >= 2"
      :id="listId"
      :options="options"
      :active="active"
      :label="label"
      :loading="results.isFetching.value"
      @pick="pick"
      @highlight="(i) => (active = i)"
    />
  </div>
</template>
