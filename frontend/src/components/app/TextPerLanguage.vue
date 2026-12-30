<script setup lang="ts">
// A text in as many languages as somebody wants: a tab each, any language can be added. A
// language without a text here shows what `inherited` has for it, else readers see
// another one's.
import { Link2, Plus, Trash2 } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Label } from '@/components/ui/label'
import SuggestionList from '@/features/works/components/SuggestionList.vue'
import { useListbox } from '@/features/works/composables/useTerms'
import { LOCALES } from '@/i18n'
import { languageName } from '@/lib/displayNames'
import { keyboard } from '@/lib/keyboard'
import { languagesFor, textFor, type Language, type Texts } from '@/lib/texts'
import { cn } from '@/lib/utils'

const props = defineProps<{
  /** The field's id: `<id>-de` while German is open. */
  id: string
  /** Left out where a heading above says what it is. */
  label?: string
  rows?: number
  placeholder?: string
  disabled?: boolean
  /** The texts shown where this has none, by language … */
  inherited?: Texts
  /** … and whose they are, in words. */
  inheritedFrom?: string
}>()
const model = defineModel<Texts>({ required: true })
const { t, locale } = useI18n()
const nameOf = (code: string) => languageName(code, locale.value)

const own = (code: string) => !!model.value[code]?.trim()
const lent = (code: string) => props.inherited?.[code]?.trim() ?? ''

/** Added here, nothing written yet. */
const added = ref<string[]>([])
const tabs = computed(() => {
  const codes = [...Object.keys(model.value).filter(own), ...Object.keys(props.inherited ?? {})]
  const known = [...codes.filter((code) => own(code) || lent(code)), ...added.value]
  const first = [locale.value, ...LOCALES.filter((code) => known.includes(code))]
  return [...new Set([...first, ...known])]
})
const chosen = ref('')
const active = computed(() => {
  if (tabs.value.includes(chosen.value)) return chosen.value
  const { language } = textFor({ ...props.inherited, ...model.value }, locale.value)
  return tabs.value.includes(language) ? language : locale.value
})
const field = ref<HTMLTextAreaElement | null>(null)
async function open(code: string) {
  chosen.value = code
  await nextTick()
  field.value?.focus()
}
function step(by: number) {
  const { length } = tabs.value
  chosen.value = tabs.value[(tabs.value.indexOf(active.value) + by + length) % length]!
  void nextTick(() => document.getElementById(`${props.id}-tab-${active.value}`)?.focus())
}

// Both may change before the page has drawn the first (a browser filling in the form).
let latest = model.value
/** The languages it came with: one of these is emptied, any other just goes. */
let saved = Object.keys(latest)
watch(model, (texts) => {
  if (JSON.stringify(texts) !== JSON.stringify(latest)) saved = Object.keys(texts)
  latest = texts
})
function set(code: string, text: string) {
  latest = { ...latest, [code]: text }
  if (!text && !saved.includes(code)) {
    delete latest[code]
    // Emptied, not removed: its tab stays.
    if (!added.value.includes(code)) added.value.push(code)
  }
  model.value = latest
}
function remove(code: string) {
  set(code, '')
  added.value = added.value.filter((other) => other !== code)
  if (!lent(code)) chosen.value = ''
}
const removable = computed(() => own(active.value) || added.value.includes(active.value))

const query = ref('')
const adding = ref(false)
const search = ref<HTMLInputElement | null>(null)
const options = computed(() => languagesFor(query.value, locale.value, tabs.value))
const { open: listed, active: highlighted, onKeydown } = useListbox<Language>(options, add)
watch(query, () => (highlighted.value = 0))
async function startAdding() {
  adding.value = true
  query.value = ''
  highlighted.value = 0
  listed.value = true
  await nextTick()
  search.value?.focus()
}
function add({ code }: Language) {
  added.value.push(code)
  adding.value = false
  void open(code)
}
const listId = computed(() => `${props.id}-languages`)
const optionLabel = (language: Language) => language.name
</script>

<template>
  <div class="grid min-w-0 gap-1.5">
    <Label :for="`${id}-${active}`" :class="!label && 'sr-only'">
      {{ label ?? nameOf(active) }}
      <span v-if="label" class="sr-only">({{ nameOf(active) }})</span>
    </Label>
    <div
      class="min-w-0 rounded-lg border border-input focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/50 dark:bg-input/30"
      :class="disabled && 'opacity-50'"
      :data-testid="`${id}-texts`"
    >
      <div class="flex flex-wrap items-center gap-1 border-b p-1">
        <div class="contents" role="tablist" :aria-label="t('texts.languages')">
          <button
            v-for="code in tabs"
            :id="`${id}-tab-${code}`"
            :key="code"
            type="button"
            role="tab"
            :aria-selected="code === active"
            :aria-controls="`${id}-panel`"
            :tabindex="code === active ? 0 : -1"
            :class="
              cn(
                'inline-flex h-7 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium transition-colors pointer-coarse:h-9',
                code === active
                  ? 'bg-primary/10 text-primary'
                  : 'hover:bg-muted ' + (own(code) ? 'text-foreground' : 'text-muted-foreground'),
              )
            "
            :title="!own(code) && lent(code) ? inheritedFrom : undefined"
            :data-testid="`${id}-tab-${code}`"
            @click="open(code)"
            @keydown.right.prevent="step(1)"
            @keydown.left.prevent="step(-1)"
          >
            {{ nameOf(code) }}
            <Link2 v-if="!own(code) && lent(code)" class="size-3.5" aria-hidden="true" />
          </button>
        </div>
        <div v-if="adding" class="relative max-w-52 min-w-36 flex-1">
          <input
            v-bind="keyboard.search"
            :id="`${id}-language`"
            ref="search"
            v-model="query"
            role="combobox"
            autocomplete="off"
            :placeholder="t('texts.find')"
            :aria-label="t('texts.find')"
            :aria-expanded="listed"
            :aria-controls="listId"
            :aria-activedescendant="
              listed && options.length ? `${listId}-option-${highlighted}` : undefined
            "
            class="h-7 w-full rounded-md bg-muted px-2.5 text-base outline-none placeholder:text-muted-foreground md:text-xs pointer-coarse:h-9"
            :data-testid="`${id}-language`"
            @input="listed = true"
            @blur="adding = false"
            @keydown.esc.prevent.stop="adding = false"
            @keydown.enter.prevent
            @keydown="onKeydown"
          />
          <SuggestionList
            v-if="listed"
            :id="listId"
            :options="options"
            :active="highlighted"
            :label="optionLabel"
            @pick="add"
            @highlight="(i) => (highlighted = i)"
          />
        </div>
        <button
          v-else-if="!disabled"
          type="button"
          class="inline-flex h-7 items-center gap-1 rounded-md px-2 text-xs text-muted-foreground transition-colors hover:bg-muted hover:text-foreground pointer-coarse:h-9"
          :data-testid="`${id}-add-language`"
          @click="startAdding"
        >
          <Plus class="size-3.5" /> {{ t('texts.add') }}
        </button>
      </div>
      <div :id="`${id}-panel`" role="tabpanel" :aria-labelledby="`${id}-tab-${active}`">
        <!-- eslint-disable-next-line vuejs-accessibility/form-control-has-label -- the label above names it -->
        <textarea
          :id="`${id}-${active}`"
          :key="active"
          ref="field"
          :value="model[active] ?? ''"
          :lang="active"
          dir="auto"
          :rows="rows ?? 3"
          :placeholder="lent(active) || placeholder"
          :disabled="disabled"
          class="block field-sizing-content max-h-[60dvh] w-full resize-none bg-transparent px-3 py-2.5 text-base leading-relaxed outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed md:text-sm"
          :style="{ minHeight: `${(rows ?? 3) * 1.625 + 1.25}em` }"
          @input="set(active, ($event.target as HTMLTextAreaElement).value)"
        />
      </div>
      <!-- Always there, so nothing moves with the first letter. -->
      <div class="flex h-8 items-center gap-3 px-3 pb-1 text-xs text-muted-foreground">
        <template v-if="!own(active) && lent(active)">
          <span class="truncate">{{ inheritedFrom }}</span>
          <button
            v-if="!disabled"
            type="button"
            class="shrink-0 text-primary hover:underline"
            :data-testid="`${id}-take`"
            @click="(set(active, lent(active)), field?.focus())"
          >
            {{ t('texts.take') }}
          </button>
        </template>
        <button
          v-if="removable && !disabled"
          type="button"
          class="ml-auto inline-flex shrink-0 items-center gap-1 hover:text-foreground"
          :data-testid="`${id}-remove`"
          @click="remove(active)"
        >
          <Trash2 class="size-3.5" /> {{ t('texts.remove', { language: nameOf(active) }) }}
        </button>
      </div>
    </div>
  </div>
</template>
