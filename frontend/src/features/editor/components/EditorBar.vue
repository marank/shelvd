<script setup lang="ts">
// What will be saved, by level, and the buttons.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { LEVELS } from '@/lib/itemFields'
import type { Change } from '../composables/useDrafts'
import { useEditor } from '../composables/useEditor'
import { useEditorLabels } from '../composables/useEditorLabels'
import { labelKey } from '../fields'

const { t } = useI18n()
const editor = useEditor()
const labels = useEditorLabels()
function name({ level, id }: Change) {
  if (level === 'work') return t('levels.work')
  const release = editor.releases.value.find((r) => r.id === id)
  const item = editor.items.value.find((i) => i.id === id)
  const of = release ? labels.release(release) : item ? labels.fullCopy(item) : ''
  return `${t(`levels.${level}`)} ${of}`
}
const list = computed(() =>
  editor.changes.value.map((change) => ({
    id: change.id,
    icon: LEVELS.find((l) => l.key === change.level)!.icon,
    name: name(change),
    fields: change.fields.map((f) => t(labelKey({ level: change.level, name: f }))).join(', '),
  })),
)
const error = computed(() => editor.save.error.value?.message)
</script>

<template>
  <footer
    class="sticky bottom-0 z-20 flex flex-wrap items-center gap-x-4 gap-y-2 border-t bg-background/90 px-4 py-2.5 backdrop-blur md:px-6"
  >
    <div class="min-w-0 flex-1 basis-60 text-sm">
      <p v-if="error" class="text-destructive" role="alert" data-testid="edit-error">{{ error }}</p>
      <ul
        v-if="list.length"
        class="max-h-20 space-y-0.5 overflow-y-auto"
        data-testid="editor-changes"
      >
        <li v-for="entry in list" :key="entry.id" class="flex items-start gap-1.5">
          <component :is="entry.icon" class="mt-0.5 size-4 shrink-0 text-muted-foreground" />
          <span class="min-w-0"
            ><span class="font-medium">{{ entry.name }}:</span> {{ entry.fields }}</span
          >
        </li>
      </ul>
      <p v-else class="text-muted-foreground">{{ t('editor.noChanges') }}</p>
    </div>
    <div class="ml-auto flex gap-2">
      <Button
        type="button"
        variant="ghost"
        :disabled="!list.length"
        data-testid="editor-discard"
        @click="editor.discard()"
        >{{ t('editor.discard') }}</Button
      >
      <Button
        type="submit"
        :disabled="!list.length || editor.save.isPending.value"
        data-testid="edit-save"
      >
        <Spinner v-if="editor.save.isPending.value" /> {{ t('actions.save') }}
      </Button>
    </div>
  </footer>
</template>
