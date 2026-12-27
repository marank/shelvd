<script setup lang="ts">
// One field's change: old → new; of several values only what is added and removed stands out.
import { ArrowRight, Plus } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { ChangeEntry } from '@/api/types'
import { useChangeValues } from '../composables/useChangeValues'

const props = defineProps<{
  field: ChangeEntry['fields'][number]
  /** Only the new value: the old ones differ and stand with each entry. */
  onlyNew?: boolean
}>()
const { t } = useI18n()
const { shown, joined } = useChangeValues()

const LISTS = [
  'genres',
  'developers',
  'series',
  'franchises',
  'modes',
  'perspectives',
  'release_developers',
  'tags',
]
const TEXTS = ['summary', 'summary_de', 'summary_en', 'notes']
const isList = computed(() => !props.onlyNew && LISTS.includes(props.field.name))
const isText = computed(() => TEXTS.includes(props.field.name))
const values = computed(() => {
  const { old, new: now } = props.field
  const has = (list: typeof old, name: string) => list.some((value) => value.name === name)
  return [
    ...old.map((value) => ({ ...value, change: has(now, value.name) ? 'kept' : 'removed' })),
    ...now.filter((value) => !has(old, value.name)).map((value) => ({ ...value, change: 'added' })),
  ]
})
const CHIP: Record<string, string> = {
  kept: 'text-muted-foreground',
  removed: 'border-dashed text-muted-foreground line-through',
  added: 'border-success/40 bg-success/10 font-medium',
}
</script>

<template>
  <ul v-if="isList" class="flex flex-wrap gap-1" data-testid="change-list">
    <li
      v-for="value in values"
      :key="value.name"
      class="inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-xs"
      :class="CHIP[value.change]"
      :data-change="value.change"
    >
      <Plus v-if="value.change === 'added'" class="size-3 text-success" aria-hidden="true" />
      {{ shown(field.name, value.name) }}
      <span v-if="value.is_new" class="font-normal text-muted-foreground">
        · {{ t('assistant.changes.isNew') }}
      </span>
    </li>
  </ul>
  <div
    v-else
    class="min-w-0 text-sm break-words"
    :class="
      isText ? 'grid gap-1 whitespace-pre-line' : 'flex flex-wrap items-center gap-x-2 gap-y-1'
    "
  >
    <template v-if="!onlyNew && field.old.length">
      <span
        class="min-w-0 text-muted-foreground"
        :class="isText ? 'line-clamp-3' : field.new.length > 0 && 'line-through decoration-1'"
        data-testid="change-old"
        >{{ joined(field.name, field.old) }}</span
      >
      <ArrowRight
        class="size-3.5 shrink-0 text-muted-foreground"
        :class="isText && 'rotate-90'"
        aria-hidden="true"
      />
    </template>
    <span
      class="min-w-0 justify-self-start rounded-md px-1.5 py-0.5"
      :class="
        field.new.length ? 'bg-success/10 font-medium' : 'bg-destructive/10 text-muted-foreground'
      "
      data-testid="change-new"
    >
      {{ joined(field.name, field.new) }}
      <span
        v-if="field.new.some((value) => value.is_new)"
        class="text-xs font-normal text-muted-foreground"
      >
        · {{ t('assistant.changes.isNew') }}
      </span>
    </span>
  </div>
</template>
