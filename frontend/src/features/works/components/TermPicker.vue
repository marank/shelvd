<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  useListbox,
  useSuggestions,
  type PickedTerm,
  type Suggestion,
  type TermKind,
} from '../composables/useTerms'
import PickedBox from './PickedBox.vue'
import SuggestionList from './SuggestionList.vue'

/**
 * Picks catalog terms (companies, genres, series) with suggestions while typing: picked
 * ones show as chips, a name nobody has yet can be created ("„xyz“ anlegen" – created on
 * save). `multiple` allows several (developers, genres, series), else one (publisher).
 */
const props = defineProps<{
  id: string
  kind: TermKind
  multiple?: boolean
  placeholder?: string
  /** Only existing terms (no "create"), e.g. picking a merge target. */
  existingOnly?: boolean
  /** Ids never suggested (the term itself when merging). */
  exclude?: string[]
}>()
const picked = defineModel<PickedTerm[]>({ required: true })
const { t } = useI18n()

type Option = { suggestion: Suggestion } | { create: string }
const query = ref('')
const options = ref<Option[]>([])
const { open, active, onKeydown } = useListbox(options, pick)
const suggestions = useSuggestions(() => props.kind, query, open)

const same = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase()
const isPicked = (s: Suggestion) =>
  picked.value.some((p) => (!!p.id && p.id === s.id) || same(p.name, s.name))
watch(
  [() => suggestions.data.value, query, picked],
  () => {
    const typed = query.value.trim()
    const found = (suggestions.data.value ?? []).filter(
      (s) => !isPicked(s) && !props.exclude?.includes(s.id ?? ''),
    )
    const known = [...(suggestions.data.value ?? []), ...picked.value].some((s) =>
      same(s.name, typed),
    )
    options.value = [
      ...found.map((suggestion) => ({ suggestion })),
      ...(typed && !known && !props.existingOnly ? [{ create: typed }] : []),
    ]
    active.value = 0
  },
  { deep: true, immediate: true },
)

function pick(option: Option) {
  const term =
    'create' in option
      ? { name: option.create }
      : { id: option.suggestion.id, name: option.suggestion.name }
  picked.value = props.multiple ? [...picked.value, term] : [term]
  query.value = ''
  if (!props.multiple) open.value = false
}
function remove(index: number) {
  picked.value = picked.value.filter((_, i) => i !== index)
}
const label = (o: Option) =>
  'create' in o ? t('picker.create', { name: o.create }) : o.suggestion.name
const uses = (o: Option) => ('create' in o ? undefined : o.suggestion.uses)
const isCreate = (o: Option) => 'create' in o
const listId = computed(() => `${props.id}-suggestions`)
</script>

<template>
  <div class="relative">
    <PickedBox
      :id="id"
      v-model:query="query"
      v-model:open="open"
      :names="picked.map((term) => term.name)"
      :placeholder="placeholder"
      :list-id="listId"
      :active-id="options.length ? `${listId}-option-${active}` : undefined"
      @remove="remove"
      @keydown="onKeydown"
    />
    <SuggestionList
      v-if="open"
      :id="listId"
      :options="options"
      :active="active"
      :label="label"
      :uses="uses"
      :is-create="isCreate"
      :loading="suggestions.isFetching.value"
      @pick="pick"
      @highlight="(i) => (active = i)"
    />
  </div>
</template>
