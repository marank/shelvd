<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import DatePrecisionInput from '@/components/app/DatePrecisionInput.vue'
import { Input } from '@/components/ui/input'
import ChoiceSelect from '@/features/items/components/ChoiceSelect.vue'
import { useChoiceOptions } from '@/features/items/components/options'
import EditionInput from '@/features/works/components/EditionInput.vue'
import TermPicker from '@/features/works/components/TermPicker.vue'
import { keyboard } from '@/lib/keyboard'
import { useEditor } from '../composables/useEditor'
import { useOrigin } from '../composables/useOrigin'
import BarcodesInput from './BarcodesInput.vue'
import CoverField from './CoverField.vue'
import EditorField from './EditorField.vue'
import EditorGroup from './EditorGroup.vue'
import TextsFields from './TextsFields.vue'
import TitleField from './TitleField.vue'

const { t } = useI18n()
const editor = useEditor()
const { gameValue } = useOrigin()
const options = useChoiceOptions()
const platformOptions = computed(() =>
  editor.platformsFor(form.value.platform_id).map((p) => ({ value: p.id, label: p.name })),
)
const form = computed(() => editor.releaseForm(editor.ids.value.release))
</script>

<template>
  <EditorGroup level="release" name="basics">
    <TitleField level="release" />
    <EditorField level="release" name="platform_id">
      <ChoiceSelect
        id="release-platform_id"
        v-model="form.platform_id"
        :options="platformOptions"
        :placeholder="
          t(
            platformOptions.length
              ? `editor.platform.${editor.kind.value}.choose`
              : `editor.platform.${editor.kind.value}.none`,
          )
        "
      />
    </EditorField>
    <EditorField level="release" name="edition">
      <EditionInput id="release-edition" v-model="form.edition" />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="release" name="cover">
    <CoverField level="release" />
  </EditorGroup>
  <EditorGroup level="release" name="date">
    <EditorField level="release" name="date" group explain>
      <DatePrecisionInput v-model="form.date" :placeholder="gameValue('date')" />
    </EditorField>
    <EditorField level="release" name="region">
      <ChoiceSelect id="release-region" v-model="form.region" :options="options('region')" />
    </EditorField>
    <EditorField level="release" name="publisher">
      <TermPicker id="release-publisher" v-model="form.publisher" kind="companies" />
    </EditorField>
    <EditorField level="release" name="release_developers" explain>
      <TermPicker
        id="release-release_developers"
        v-model="form.release_developers"
        :placeholder="gameValue('release_developers')"
        kind="companies"
        multiple
      />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="release" name="players">
    <EditorField level="release" name="players_offline">
      <Input
        id="release-players_offline"
        v-model="form.players_offline"
        type="number"
        min="1"
        inputmode="numeric"
      />
    </EditorField>
    <EditorField level="release" name="players_online">
      <Input
        id="release-players_online"
        v-model="form.players_online"
        type="number"
        min="1"
        inputmode="numeric"
      />
    </EditorField>
    <EditorField level="release" name="age_rating">
      <Input
        v-bind="keyboard.code"
        id="release-age_rating"
        v-model="form.age_rating"
        placeholder="USK 12"
      />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="release" name="numbers">
    <EditorField level="release" name="product_code">
      <Input
        v-bind="keyboard.code"
        id="release-product_code"
        v-model="form.product_code"
        class="font-mono"
        placeholder="LA-H-AAAAA-EUR"
      />
    </EditorField>
    <EditorField level="release" name="release_number">
      <Input
        id="release-release_number"
        v-model="form.release_number"
        type="number"
        min="1"
        inputmode="numeric"
      />
    </EditorField>
    <EditorField level="release" name="barcodes" wide>
      <BarcodesInput id="release-barcodes" v-model="form.barcodes" />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="release" name="texts">
    <TextsFields level="release" />
  </EditorGroup>
</template>
