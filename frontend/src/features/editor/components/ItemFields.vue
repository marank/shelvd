<script setup lang="ts">
import { RotateCcw } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import ChoiceSelect from '@/features/items/components/ChoiceSelect.vue'
import { useChoiceOptions } from '@/features/items/components/options'
import { useLocations, usePeople } from '@/features/library/composables/useReference'
import { keyboard } from '@/lib/keyboard'
import { useEditor } from '../composables/useEditor'
import CoverField from './CoverField.vue'
import EditorField from './EditorField.vue'

const { t } = useI18n()
const editor = useEditor()
const options = useChoiceOptions()
const locations = useLocations(editor.libraryId)
const people = usePeople(editor.libraryId)
const locationOptions = computed(() =>
  (locations.data.value ?? []).map((l) => ({ value: l.id, label: l.path })),
)
const peopleOptions = computed(() =>
  (people.data.value ?? []).map((p) => ({ value: p.id, label: p.name })),
)
const form = computed(() => editor.itemForm(editor.ids.value.item))
const inherited = computed(
  () =>
    editor.releaseForm(editor.ids.value.release).title.trim() ||
    editor.workForm(editor.workId.value).title,
)
</script>

<template>
  <EditorField level="item" name="title" wide explain>
    <div class="flex flex-wrap gap-2">
      <Input
        v-bind="keyboard.name"
        id="item-title"
        v-model="form.title"
        class="min-w-48 flex-1"
        :placeholder="inherited"
      />
      <Button
        v-if="form.title.trim()"
        type="button"
        variant="outline"
        data-testid="original-title"
        @click="form.title = ''"
      >
        <RotateCcw class="size-4" /> {{ t('editor.useOriginal') }}
      </Button>
    </div>
  </EditorField>
  <CoverField level="item" />
  <EditorField level="item" name="format">
    <ChoiceSelect id="item-format" v-model="form.format" :options="options('format')" />
  </EditorField>
  <EditorField level="item" name="status">
    <ChoiceSelect id="item-status" v-model="form.status" :options="options('status')" />
  </EditorField>
  <EditorField level="item" name="condition">
    <ChoiceSelect
      id="item-condition"
      v-model="form.condition"
      optional
      :options="options('condition')"
    />
  </EditorField>
  <EditorField level="item" name="completeness">
    <ChoiceSelect
      id="item-completeness"
      v-model="form.completeness"
      optional
      :options="options('completeness')"
    />
  </EditorField>
  <EditorField level="item" name="location_id">
    <ChoiceSelect
      id="item-location_id"
      v-model="form.location_id"
      optional
      :options="locationOptions"
    />
  </EditorField>
  <EditorField level="item" name="owner_id">
    <ChoiceSelect id="item-owner_id" v-model="form.owner_id" optional :options="peopleOptions" />
  </EditorField>
  <EditorField level="item" name="acquired_on">
    <Input id="item-acquired_on" v-model="form.acquired_on" type="date" />
  </EditorField>
  <EditorField level="item" name="purchase_price">
    <Input
      id="item-purchase_price"
      v-model="form.purchase_price"
      type="number"
      min="0"
      step="0.01"
      inputmode="decimal"
    />
  </EditorField>
  <EditorField level="item" name="current_value">
    <Input
      id="item-current_value"
      v-model="form.current_value"
      type="number"
      min="0"
      step="0.01"
      inputmode="decimal"
    />
  </EditorField>
  <EditorField level="item" name="tags">
    <Input
      v-bind="keyboard.name"
      id="item-tags"
      v-model="form.tags"
      :placeholder="t('items.tagsHint')"
    />
  </EditorField>
  <EditorField level="item" name="notes" wide>
    <Textarea id="item-notes" v-model="form.notes" rows="4" />
  </EditorField>
</template>
