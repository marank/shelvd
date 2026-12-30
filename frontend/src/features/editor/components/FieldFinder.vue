<script setup lang="ts">
// "Where do I change …?": finds a field by its name, other words for it or what it is for,
// says on which level it sits and leads there. On phones a button beside the path, whose
// field takes its place.
import { Search } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useListbox } from '@/features/works/composables/useTerms'
import { LEVELS } from '@/lib/itemFields'
import { cn } from '@/lib/utils'
import { keyboard } from '@/lib/keyboard'
import { useEditor } from '../composables/useEditor'
import { EDITOR_FIELDS, type EditorFieldRef } from '../fields'

const i18n = useI18n()
const { t } = i18n
const editor = useEditor()
const query = ref('')
/** Phones: the field is there instead of the button. */
const searching = defineModel<boolean>('searching', { default: false })
async function search() {
  searching.value = true
  await nextTick()
  document.getElementById('field-finder')?.focus()
}
function leave() {
  open.value = false
  searching.value = false
}

const all = computed(() =>
  EDITOR_FIELDS.filter((field) => editor.branchFor(field.level)).map((field) => {
    const path = `${field.level}.${field.name}`
    const label = editor.labelOf(field)
    const words = i18n.te(`editor.words.${path}`) ? t(`editor.words.${path}`) : ''
    return { ...field, path, label, hint: editor.hintOf(field), words }
  }),
)
const options = computed(() => {
  const typed = query.value.trim().toLowerCase()
  if (!typed) return all.value
  const rank = (o: (typeof all.value)[number]) =>
    [`${o.label} ${o.words}`, o.hint].findIndex((s) => s.toLowerCase().includes(typed))
  return all.value
    .map((o) => ({ o, rank: rank(o) }))
    .filter(({ rank }) => rank >= 0)
    .sort((a, b) => a.rank - b.rank)
    .map(({ o }) => o)
})
const { open, active, onKeydown } = useListbox<EditorFieldRef>(options, pick)
watch(options, () => (active.value = 0))

function pick(field: EditorFieldRef) {
  leave()
  query.value = ''
  void editor.goTo(field)
}
const icon = (field: EditorFieldRef) => LEVELS.find((l) => l.key === field.level)!.icon
</script>

<template>
  <Button
    v-if="!searching"
    type="button"
    size="icon"
    variant="ghost"
    class="shrink-0 lg:hidden"
    :aria-label="t('editor.find')"
    data-testid="open-finder"
    @click="search"
  >
    <Search class="size-4" />
  </Button>
  <div :class="cn('relative w-full', !searching && 'max-lg:hidden')">
    <Search
      class="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground"
    />
    <Input
      v-bind="keyboard.search"
      id="field-finder"
      v-model="query"
      role="combobox"
      autocomplete="off"
      class="pl-8"
      :placeholder="t('editor.find')"
      :aria-label="t('editor.find')"
      :aria-expanded="open"
      aria-controls="field-finder-list"
      :aria-activedescendant="open && options.length ? `field-finder-${active}` : undefined"
      data-testid="field-finder"
      @focus="open = true"
      @input="open = true"
      @blur="leave"
      @keydown="onKeydown"
      @keydown.enter.prevent
    />
    <div
      v-if="open"
      id="field-finder-list"
      role="listbox"
      class="absolute left-0 z-30 mt-1 max-h-80 w-full overflow-y-auto rounded-lg border bg-popover p-1 text-popover-foreground shadow-md lg:w-96"
    >
      <p v-if="!options.length" class="px-2 py-1.5 text-sm text-muted-foreground">
        {{ t('editor.findNone') }}
      </p>
      <!-- mousedown: before the input's blur closes the list -->
      <div
        v-for="(option, i) in options"
        :id="`field-finder-${i}`"
        :key="option.path"
        role="option"
        tabindex="-1"
        :aria-selected="i === active"
        :class="cn('flex cursor-pointer gap-2 rounded-md px-2 py-1.5', i === active && 'bg-accent')"
        :data-testid="`find-${option.level}-${option.name}`"
        @mousedown.prevent="pick(option)"
        @mousemove="active = i"
      >
        <component :is="icon(option)" class="mt-0.5 size-4 shrink-0 text-muted-foreground" />
        <span class="min-w-0">
          <span class="block text-sm">
            <span class="text-muted-foreground">{{ t(`levels.${option.level}`) }} › </span>
            <span class="font-medium">{{ option.label }}</span>
          </span>
          <span class="block text-xs text-muted-foreground">{{ option.hint }}</span>
        </span>
      </div>
    </div>
  </div>
</template>
