<script setup lang="ts">
// The two descriptions of a level: the one that comes down from the level above in every
// language it isn't written in here, and the one that is this level's alone.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import TextPerLanguage from '@/components/app/TextPerLanguage.vue'
import type { FieldLevel } from '@/lib/itemFields'
import { useEditor } from '../composables/useEditor'
import { useOrigin } from '../composables/useOrigin'
import EditorField from './EditorField.vue'

const props = defineProps<{ level: FieldLevel }>()
const { t } = useI18n()
const editor = useEditor()
const { textsAbove, inheritance } = useOrigin()
const form = computed(() => {
  const id = editor.ids.value[props.level]
  if (props.level === 'work') return editor.workForm(id)
  return props.level === 'release' ? editor.releaseForm(id) : editor.itemForm(id)
})
const above = computed(() => textsAbove(props.level))
const from = computed(() => {
  const link = inheritance(props.level, 'summaries')
  return link && t(`editor.origin.from.${link.from}`)
})
</script>

<template>
  <EditorField :level="level" name="summaries" group wide>
    <TextPerLanguage
      :id="`${level}-summary`"
      v-model="form.summaries"
      :rows="5"
      :inherited="above"
      :inherited-from="from"
    />
  </EditorField>
  <EditorField :level="level" name="remarks" group wide explain>
    <TextPerLanguage :id="`${level}-remarks`" v-model="form.remarks" :rows="3" />
  </EditorField>
</template>
