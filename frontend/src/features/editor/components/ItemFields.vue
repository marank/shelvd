<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import TextPerLanguage from '@/components/app/TextPerLanguage.vue'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import ChoiceSelect from '@/features/items/components/ChoiceSelect.vue'
import { useChoiceOptions } from '@/features/items/components/options'
import { useLocations, usePeople } from '@/features/library/composables/useReference'
import { keyboard } from '@/lib/keyboard'
import { useEditor } from '../composables/useEditor'
import CoverField from './CoverField.vue'
import EditorField from './EditorField.vue'
import EditorGroup from './EditorGroup.vue'
import PlayFields from './PlayFields.vue'
import TitleField from './TitleField.vue'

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
</script>

<template>
  <EditorGroup level="item" name="basics">
    <TitleField level="item" />
    <EditorField level="item" name="format">
      <ChoiceSelect id="item-format" v-model="form.format" :options="options('format')" />
    </EditorField>
    <EditorField level="item" name="status">
      <ChoiceSelect id="item-status" v-model="form.status" :options="options('status')" />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="item" name="cover">
    <CoverField level="item" />
  </EditorGroup>
  <EditorGroup level="item" name="state">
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
  </EditorGroup>
  <EditorGroup level="item" name="place">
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
  </EditorGroup>
  <EditorGroup level="item" name="purchase">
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
    <EditorField level="item" name="valued_on">
      <Input id="item-valued_on" v-model="form.valued_on" type="date" />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="item" name="sale">
    <EditorField level="item" name="sold_on">
      <Input id="item-sold_on" v-model="form.sold_on" type="date" />
    </EditorField>
    <EditorField level="item" name="sold_price">
      <Input
        id="item-sold_price"
        v-model="form.sold_price"
        type="number"
        min="0"
        step="0.01"
        inputmode="decimal"
      />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="item" name="notes">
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
    <EditorField level="item" name="remarks" group wide explain>
      <TextPerLanguage id="item-remarks" v-model="form.remarks" :rows="3" />
    </EditorField>
  </EditorGroup>
  <PlayFields level="item" />
</template>
