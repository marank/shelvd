<script setup lang="ts">
import { computed } from 'vue'
import TextPerLanguage from '@/components/app/TextPerLanguage.vue'
import { Input } from '@/components/ui/input'
import TermPicker from '@/features/works/components/TermPicker.vue'
import { keyboard } from '@/lib/keyboard'
import { useEditor } from '../composables/useEditor'
import { GAME_MODES, PERSPECTIVES } from '../fields'
import ChoiceChips from './ChoiceChips.vue'
import CoverField from './CoverField.vue'
import EditorField from './EditorField.vue'
import LanguagesInput from './LanguagesInput.vue'
import PlayTimesInput from './PlayTimesInput.vue'
import VideosInput from './VideosInput.vue'

const editor = useEditor()
const form = computed(() => editor.workForm(editor.workId.value))
</script>

<template>
  <EditorField level="work" name="title" wide>
    <Input v-bind="keyboard.name" id="work-title" v-model="form.title" required />
  </EditorField>
  <CoverField level="work" />
  <EditorField level="work" name="franchises" explain>
    <TermPicker id="work-franchises" v-model="form.franchises" kind="franchises" multiple />
  </EditorField>
  <EditorField level="work" name="series" explain>
    <TermPicker id="work-series" v-model="form.series" kind="series" multiple />
  </EditorField>
  <EditorField level="work" name="developers" explain>
    <TermPicker id="work-developers" v-model="form.developers" kind="companies" multiple />
  </EditorField>
  <EditorField level="work" name="first_release_date" explain>
    <Input id="work-first_release_date" v-model="form.first_release_date" type="date" />
  </EditorField>
  <EditorField level="work" name="genres" wide>
    <TermPicker id="work-genres" v-model="form.genres" kind="genres" multiple />
  </EditorField>
  <EditorField level="work" name="game_modes" group>
    <ChoiceChips v-model="form.game_modes" choice="game_mode" :known="GAME_MODES" />
  </EditorField>
  <EditorField level="work" name="perspectives" group>
    <ChoiceChips v-model="form.perspectives" choice="perspective" :known="PERSPECTIVES" />
  </EditorField>
  <EditorField level="work" name="languages" group wide>
    <LanguagesInput v-model="form.languages" />
  </EditorField>
  <EditorField level="work" name="play_times" group explain>
    <PlayTimesInput v-model="form.play_times" />
  </EditorField>
  <EditorField level="work" name="videos" group wide explain>
    <VideosInput v-model="form.videos" />
  </EditorField>
  <EditorField level="work" name="summaries" group wide>
    <TextPerLanguage id="work-summary" v-model="form.summaries" :rows="6" />
  </EditorField>
</template>
