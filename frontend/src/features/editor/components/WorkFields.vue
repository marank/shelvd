<script setup lang="ts">
import { computed } from 'vue'
import DatePrecisionInput from '@/components/app/DatePrecisionInput.vue'
import { Input } from '@/components/ui/input'
import ChoiceSelect from '@/features/items/components/ChoiceSelect.vue'
import { useChoiceOptions } from '@/features/items/components/options'
import TermPicker from '@/features/works/components/TermPicker.vue'
import WorksPicker from '@/features/works/components/WorksPicker.vue'
import { keyboard } from '@/lib/keyboard'
import { releaseLabel } from '@/features/works/composables/labels'
import { NEW } from '../composables/blankRelease'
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
/** The releases that have a cover the game could show. */
const covered = computed(() =>
  editor.releases.value
    .filter((r) => r.id !== NEW && editor.hasCover(r))
    .map((r) => ({ value: r.id, label: releaseLabel(r) })),
)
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
    <EditorField level="work" name="cover_release_id">
      <ChoiceSelect
        id="work-cover_release_id"
        v-model="form.cover_release_id"
        optional
        :options="covered"
      />
    </EditorField>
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
  <EditorGroup level="work" name="relations">
    <EditorField level="work" name="variant">
      <ChoiceSelect
        id="work-variant"
        v-model="form.variant"
        optional
        :options="options('variant')"
      />
    </EditorField>
    <EditorField level="work" name="based_on_id">
      <WorksPicker
        id="work-based_on_id"
        v-model="form.based_on_id"
        :exclude="editor.workId.value"
      />
    </EditorField>
    <EditorField level="work" name="part_ids">
      <WorksPicker
        id="work-part_ids"
        v-model="form.part_ids"
        multiple
        :exclude="editor.workId.value"
      />
    </EditorField>
    <EditorField level="work" name="sort_title">
      <Input
        v-bind="keyboard.name"
        id="work-sort_title"
        v-model="form.sort_title"
        :placeholder="form.title"
      />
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
