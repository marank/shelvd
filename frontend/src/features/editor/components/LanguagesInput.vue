<script setup lang="ts">
// The game's languages and what of it is in each: voices, subtitles, menus.
import { X } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import NativeSelect from '@/components/app/NativeSelect.vue'
import { useChoiceLabel } from '@/lib/itemFields'
import { LANGUAGES, type Languages } from '../fields'

const KINDS = ['audio', 'subtitles', 'interface'] as const
const model = defineModel<Languages>({ required: true })
const { t } = useI18n()
const label = useChoiceLabel()
const named = (names: string[]) =>
  names
    .map((name) => ({ value: name, label: label('language', name) }))
    .sort((a, b) => a.label.localeCompare(b.label))
const rows = computed(() => named(Object.keys(model.value)))
const others = computed(() => named(LANGUAGES.filter((name) => !(name in model.value))))

const add = computed({
  get: () => '',
  set: (name: string) => {
    if (name) model.value = { ...model.value, [name]: [] }
  },
})
function toggle(name: string, kind: (typeof KINDS)[number]) {
  const has = model.value[name] ?? []
  model.value = {
    ...model.value,
    [name]: KINDS.filter((k) => (k === kind ? !has.includes(k) : has.includes(k))),
  }
}
function remove(name: string) {
  model.value = Object.fromEntries(Object.entries(model.value).filter(([key]) => key !== name))
}
</script>

<template>
  <div class="space-y-2">
    <table v-if="rows.length" class="w-full text-sm">
      <thead>
        <tr class="text-xs text-muted-foreground">
          <th class="py-1 text-left font-normal">
            <span class="sr-only">{{ t('itemFields.game.languages') }}</span>
          </th>
          <th v-for="kind in KINDS" :key="kind" class="w-16 py-1 text-center font-normal">
            {{ t(`game.languageKinds.${kind}`) }}
          </th>
          <th class="w-8"><span class="sr-only"></span></th>
        </tr>
      </thead>
      <tbody class="divide-y">
        <tr v-for="row in rows" :key="row.value" :data-language="row.value">
          <td class="py-1.5 pr-2">{{ row.label }}</td>
          <td v-for="kind in KINDS" :key="kind" class="text-center">
            <input
              type="checkbox"
              class="size-4 accent-primary"
              :checked="model[row.value]?.includes(kind)"
              :aria-label="`${row.label}: ${t(`game.languageKinds.${kind}`)}`"
              :data-kind="kind"
              @change="toggle(row.value, kind)"
            />
          </td>
          <td class="text-right">
            <button
              type="button"
              class="rounded-sm p-1 text-muted-foreground hover:text-foreground"
              :aria-label="t('picker.remove', { name: row.label })"
              @click="remove(row.value)"
            >
              <X class="size-3.5" />
            </button>
          </td>
        </tr>
      </tbody>
    </table>
    <NativeSelect
      v-model="add"
      class="sm:w-60"
      :aria-label="t('editor.addLanguage')"
      data-testid="add-language"
    >
      <option value="">{{ t('editor.addLanguage') }}</option>
      <option v-for="option in others" :key="option.value" :value="option.value">
        {{ option.label }}
      </option>
    </NativeSelect>
  </div>
</template>
