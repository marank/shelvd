<script setup lang="ts">
// One field of a level: its label, whether it was changed (and the way back), and – where it
// isn't obvious or the search led here – what it is for.
import { RotateCcw } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Label } from '@/components/ui/label'
import type { FieldLevel } from '@/lib/itemFields'
import { cn } from '@/lib/utils'
import { useEditor } from '../composables/useEditor'
import { labelKey } from '../fields'

const props = defineProps<{
  level: FieldLevel
  name: string
  wide?: boolean
  /** Always explain it, not only when the search led here. */
  explain?: boolean
  /** Several controls: the label is a caption, not one input's. */
  group?: boolean
}>()
const { t } = useI18n()
const editor = useEditor()
const id = computed(() => editor.ids.value[props.level])
const changed = computed(() => editor.changed(id.value, props.name))
const found = computed(() => editor.found.value === `${props.level}.${props.name}`)
const label = computed(() => t(labelKey(props)))
</script>

<template>
  <div
    :class="
      cn(
        'grid min-w-0 content-start gap-1.5 rounded-md',
        wide && '@xl:col-span-2',
        found && 'ring-2 ring-primary/40 ring-offset-8 ring-offset-background',
      )
    "
    :role="group ? 'group' : undefined"
    :aria-label="group ? label : undefined"
    :data-edit="`${level}.${name}`"
  >
    <div class="flex h-5 items-center gap-1.5">
      <span v-if="group" class="text-sm font-medium">{{ label }}</span>
      <Label v-else :for="`${level}-${name}`">{{ label }}</Label>
      <template v-if="changed">
        <span class="size-1.5 rounded-full bg-primary" :title="t('editor.changed')" />
        <button
          type="button"
          class="ml-auto inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
          :aria-label="t('editor.undoField', { field: label })"
          :data-testid="`undo-${level}-${name}`"
          @click="editor.undo(id, name)"
        >
          <RotateCcw class="size-3" /> {{ t('editor.undo') }}
        </button>
      </template>
    </div>
    <div data-control class="min-w-0"><slot /></div>
    <p v-if="explain || found" class="text-xs text-muted-foreground">
      {{ t(`editor.hints.${level}.${name}`) }}
    </p>
  </div>
</template>
