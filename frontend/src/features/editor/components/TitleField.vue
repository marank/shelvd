<script setup lang="ts">
// The title of one level, the same on all of them: empty, it is the one of the level above.
import { RotateCcw } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import type { FieldLevel } from '@/lib/itemFields'
import { keyboard } from '@/lib/keyboard'
import { useEditor } from '../composables/useEditor'
import EditorField from './EditorField.vue'

const props = defineProps<{ level: FieldLevel }>()
const { t } = useI18n()
const editor = useEditor()
const form = computed(() => {
  const id = editor.ids.value[props.level]
  if (props.level === 'work') return editor.workForm(id)
  return props.level === 'release' ? editor.releaseForm(id) : editor.itemForm(id)
})
const inherited = computed(() => {
  if (props.level === 'work') return ''
  return props.level === 'item' ? editor.titleOf('release') : editor.titleOf('work')
})
</script>

<template>
  <EditorField :level="level" name="title" wide>
    <div class="flex gap-2">
      <Input
        v-bind="keyboard.name"
        :id="`${level}-title`"
        v-model="form.title"
        class="min-w-0 flex-1"
        :placeholder="inherited"
        :required="level === 'work'"
      />
      <Button
        v-if="level !== 'work' && form.title.trim()"
        type="button"
        variant="outline"
        class="h-9 pointer-coarse:h-10"
        :aria-label="t('editor.useOriginal')"
        data-testid="original-title"
        @click="form.title = ''"
      >
        <RotateCcw class="size-4" />
        <span class="hidden @lg:inline">{{ t('editor.useOriginal') }}</span>
      </Button>
    </div>
  </EditorField>
</template>
