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
import { groupFields, groupOf, isRequired } from '../fields'
import InheritedMark from './InheritedMark.vue'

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
/** The only field of its group: the group's heading is its label. */
const sole = computed(() => groupFields(props.level, groupOf(props)).length === 1)
const label = computed(() => editor.labelOf(props))
</script>

<template>
  <div
    :class="
      cn(
        'relative grid min-w-0 content-start gap-1.5 rounded-md',
        wide && '@lg:col-span-2',
        found && 'ring-2 ring-primary/40 ring-offset-8 ring-offset-background',
      )
    "
    :role="group ? 'group' : undefined"
    :aria-label="group ? label : undefined"
    :data-edit="`${level}.${name}`"
  >
    <!-- Without a label of its own the way back sits above the field and takes no room. -->
    <div :class="['flex items-center gap-1.5', sole ? 'absolute right-0 bottom-full h-4' : 'h-5']">
      <span v-if="group" class="text-sm font-medium" :class="sole && 'sr-only'">{{ label }}</span>
      <Label v-else :for="`${level}-${name}`" :class="sole && 'sr-only'">{{ label }}</Label>
      <span
        v-if="isRequired(props)"
        class="-ml-1 text-sm font-medium text-primary"
        role="img"
        :title="t('editor.required.mark')"
        :aria-label="t('editor.required.mark')"
        :data-testid="`required-${level}-${name}`"
        >*</span
      >
      <span
        v-if="changed && !sole"
        class="size-1.5 rounded-full bg-primary"
        :title="t('editor.changed')"
      />
      <span class="ml-auto flex items-center gap-2">
        <button
          v-if="changed"
          type="button"
          class="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
          :aria-label="t('editor.undoField', { field: label })"
          :data-testid="`undo-${level}-${name}`"
          @click="editor.undo(id, name)"
        >
          <RotateCcw class="size-3" /> {{ t('editor.undo') }}
        </button>
        <InheritedMark v-if="!sole" :level="level" :name="name" />
      </span>
    </div>
    <div data-control class="boxes min-w-0"><slot /></div>
    <p v-if="explain || found" class="text-xs text-muted-foreground">
      {{ editor.hintOf(props) }}
    </p>
  </div>
</template>
