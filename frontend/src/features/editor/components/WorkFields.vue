<script setup lang="ts">
import { computed } from 'vue'
import DatePrecisionInput from '@/components/app/DatePrecisionInput.vue'
import ChoiceSelect from '@/features/items/components/ChoiceSelect.vue'
import { useChoiceOptions } from '@/features/items/components/options'
import TermPicker from '@/features/works/components/TermPicker.vue'
import { useEditor } from '../composables/useEditor'
import { GAME_MODES, PERSPECTIVES } from '../fields'
import ChoicePicker from './ChoicePicker.vue'
import CoverField from './CoverField.vue'
import EditorField from './EditorField.vue'
import EditorGroup from './EditorGroup.vue'
import LanguagesInput from './LanguagesInput.vue'
import PlayTimesInput from './PlayTimesInput.vue'
import PlayFields from './PlayFields.vue'
import TextsFields from './TextsFields.vue'
import TitleField from './TitleField.vue'
import VideosInput from './VideosInput.vue'

const editor = useEditor()
const options = useChoiceOptions()
const form = computed(() => editor.workForm(editor.workId.value))
</script>

<template>
  <EditorGroup level="work" name="basics">
    <TitleField level="work" />
    <EditorField level="work" name="media_type">
      <ChoiceSelect
        id="work-media_type"
        v-model="form.media_type"
        :options="options('media_type')"
      />
    </EditorField>
    <EditorField level="work" name="first_release_date" group>
      <DatePrecisionInput v-model="form.first_release_date" />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="work" name="cover">
    <CoverField level="work" />
  </EditorGroup>
  <EditorGroup level="work" name="series">
    <EditorField level="work" name="franchises" explain>
      <TermPicker id="work-franchises" v-model="form.franchises" kind="franchises" multiple />
    </EditorField>
    <EditorField level="work" name="series" explain>
      <TermPicker id="work-series" v-model="form.series" kind="series" multiple />
    </EditorField>
    <EditorField level="work" name="developers" explain>
      <TermPicker id="work-developers" v-model="form.developers" kind="companies" multiple />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="work" name="play">
    <EditorField level="work" name="genres">
      <TermPicker id="work-genres" v-model="form.genres" kind="genres" multiple />
    </EditorField>
    <EditorField level="work" name="game_modes">
      <ChoicePicker
        id="work-game_modes"
        v-model="form.game_modes"
        choice="game_mode"
        :known="GAME_MODES"
      />
    </EditorField>
    <EditorField level="work" name="perspectives">
      <ChoicePicker
        id="work-perspectives"
        v-model="form.perspectives"
        choice="perspective"
        :known="PERSPECTIVES"
      />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="work" name="languages">
    <EditorField level="work" name="languages" group wide>
      <LanguagesInput v-model="form.languages" />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="work" name="times">
    <EditorField level="work" name="play_times" group explain>
      <PlayTimesInput v-model="form.play_times" />
    </EditorField>
  </EditorGroup>
  <EditorGroup level="work" name="texts">
    <TextsFields level="work" />
    <EditorField level="work" name="videos" group wide explain>
      <VideosInput v-model="form.videos" />
    </EditorField>
  </EditorGroup>
  <PlayFields level="work" />
</template>
