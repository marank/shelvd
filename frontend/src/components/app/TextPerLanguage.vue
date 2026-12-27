<script setup lang="ts">
// A text in every language of the app: one field each, the reader's language first. An
// empty one is no text – readers of that language see another one's.
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { LOCALES } from '@/i18n'
import { languageName } from '@/lib/displayNames'
import type { Texts } from '@/lib/texts'

const props = defineProps<{
  /** The fields' ids: `<id>-de`, `<id>-en`. */
  id: string
  /** Left out where a heading above says what it is: the language alone. */
  label?: string
  rows?: number
  placeholder?: string
  disabled?: boolean
}>()
const model = defineModel<Texts>({ required: true })
const { t, locale } = useI18n()
const nameOf = (code: string) => {
  const language = languageName(code, locale.value)
  return props.label ? t('fields.inLanguage', { field: props.label, language }) : language
}
const languages = computed(() => [locale.value, ...LOCALES.filter((l) => l !== locale.value)])
// Both may change before the page has drawn the first (a browser filling in the form).
let latest = model.value
watch(model, (texts) => (latest = texts))
const set = (code: string, text: string | number) => {
  latest = { ...latest, [code]: String(text) }
  model.value = latest
}
</script>

<template>
  <div class="grid min-w-0 gap-4">
    <div v-for="code in languages" :key="code" class="grid gap-1.5">
      <Label :for="`${id}-${code}`">
        {{ nameOf(code) }}
      </Label>
      <Textarea
        :id="`${id}-${code}`"
        :model-value="model[code] ?? ''"
        :lang="code"
        :rows="rows ?? 3"
        :placeholder="placeholder"
        :disabled="disabled"
        @update:model-value="set(code, $event)"
      />
    </div>
  </div>
</template>
