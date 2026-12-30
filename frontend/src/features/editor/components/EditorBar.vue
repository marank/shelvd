<script setup lang="ts">
// What will be saved, by level, and the buttons. On phones the list is a count that opens.
import { ChevronUp, LockKeyhole } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { LEVELS } from '@/lib/itemFields'
import { cn } from '@/lib/utils'
import { NEW_ITEM } from '../composables/blankItem'
import { NEW } from '../composables/blankRelease'
import { useEditor, type EditorChange } from '../composables/useEditor'
import { useEditorLabels } from '../composables/useEditorLabels'

const { t } = useI18n()
const editor = useEditor()
const labels = useEditorLabels()
function name({ level, id }: EditorChange) {
  if (level === 'own') return t('editor.groups.item.own')
  if (level === 'work') return t('levels.work')
  if (id === NEW) return t('items.release.new')
  const release = editor.releases.value.find((r) => r.id === id)
  const item = editor.items.value.find((i) => i.id === id)
  const of = release ? labels.release(release) : item ? labels.fullCopy(item) : ''
  return `${id === NEW_ITEM ? t('editor.newItem') : t(`levels.${level}`)} ${of}`
}
const list = computed(() =>
  editor.changes.value.map((change) => ({
    id: change.id,
    icon: LEVELS.find((l) => l.key === change.level)?.icon ?? LockKeyhole,
    name: name(change),
    fields: change.fields
      .map((f) =>
        editor.labelOf({ level: change.level === 'own' ? 'work' : change.level, name: f }),
      )
      .join(', '),
  })),
)
const count = computed(() =>
  editor.changes.value.reduce((sum, change) => sum + Math.max(1, change.fields.length), 0),
)
const listed = ref(false)
const error = computed(() => editor.save.error.value?.message)
</script>

<template>
  <footer
    class="sticky bottom-0 z-20 flex items-center gap-x-4 border-t bg-background/90 px-4 py-2.5 backdrop-blur md:px-6"
  >
    <div class="min-w-0 flex-1 text-sm">
      <p v-if="error" class="text-destructive" role="alert" data-testid="edit-error">{{ error }}</p>
      <button
        v-if="list.length"
        type="button"
        class="flex items-center gap-1 pointer-coarse:py-2 sm:hidden"
        :aria-expanded="listed"
        data-testid="changes-toggle"
        @click="listed = !listed"
      >
        {{ t('editor.changes', { n: count }, count) }}
        <ChevronUp :class="cn('size-4 transition-transform', listed && 'rotate-180')" />
      </button>
      <ul
        v-if="list.length"
        :class="cn('max-h-20 space-y-0.5 overflow-y-auto', !listed && 'max-sm:hidden')"
        data-testid="editor-changes"
      >
        <li v-for="entry in list" :key="entry.id" class="flex items-start gap-1.5">
          <component :is="entry.icon" class="mt-0.5 size-4 shrink-0 text-muted-foreground" />
          <span class="min-w-0"
            ><span class="font-medium">{{ entry.name }}{{ entry.fields && ':' }}</span>
            {{ entry.fields }}</span
          >
        </li>
      </ul>
      <p v-else class="text-muted-foreground">{{ t('editor.noChanges') }}</p>
    </div>
    <div class="ml-auto flex shrink-0 gap-2">
      <Button
        type="button"
        variant="ghost"
        :class="!list.length && 'max-sm:hidden'"
        :disabled="!list.length"
        data-testid="editor-discard"
        @click="editor.reset()"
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
