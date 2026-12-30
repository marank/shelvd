<script setup lang="ts">
// One entry of the editor's tree with what hangs below it: folds in and out, leads to its
// fields, says whether it is the chosen one or changed.
import { ChevronRight } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, type RouteLocationRaw } from 'vue-router'
import { Collapsible, CollapsibleContent } from '@/components/ui/collapsible'
import { cn } from '@/lib/utils'
import { useEditor } from '../composables/useEditor'

const props = defineProps<{
  id: string
  label: string
  hint?: string
  /** None: only a heading for what is below it. */
  to?: RouteLocationRaw
  folded?: boolean
}>()
const emit = defineEmits<{ fold: []; pick: [] }>()
const { t } = useI18n()
const editor = useEditor()
const active = computed(() => editor.ids.value[editor.level.value] === props.id)
</script>

<template>
  <Collapsible as="li" :open="!folded">
    <div class="flex items-center">
      <button
        v-if="$slots.default"
        type="button"
        class="grid size-5 shrink-0 place-items-center text-muted-foreground hover:text-foreground pointer-coarse:h-10 pointer-coarse:w-7"
        :aria-expanded="!folded"
        :aria-label="t(folded ? 'editor.unfold' : 'editor.fold', { name: label })"
        :data-testid="`fold-${id}`"
        @click="emit('fold')"
      >
        <ChevronRight
          :class="cn('size-4 motion-safe:transition-transform', !folded && 'rotate-90')"
        />
      </button>
      <!-- Nothing below it: a branch of the line above leads to it instead of an arrow. -->
      <span v-else class="w-5 shrink-0 pointer-coarse:w-7" aria-hidden="true">
        <span class="-ml-[9px] block h-px bg-border" />
      </span>
      <component
        :is="to ? RouterLink : 'div'"
        v-bind="to ? { to, replace: true } : {}"
        :class="
          cn(
            'flex min-w-0 flex-1 items-center gap-2 rounded-md py-1.5 pr-2 pl-[11px] text-xs pointer-coarse:pl-3.5 pointer-coarse:text-sm motion-safe:transition-colors',
            active ? 'bg-primary/10 text-primary' : to && 'hover:bg-muted',
          )
        "
        :aria-current="active ? 'true' : undefined"
        :data-testid="`tree-${id}`"
        @click="to && emit('pick')"
      >
        <slot name="icon" />
        <span class="min-w-0 flex-1">
          <span
            class="block truncate text-[13px] leading-4 font-medium pointer-coarse:text-[15px] pointer-coarse:leading-5"
            >{{ label }}</span
          >
          <span
            v-if="hint"
            class="block truncate text-[11px] text-muted-foreground pointer-coarse:text-xs"
            >{{ hint }}</span
          >
        </span>
        <span
          v-if="editor.changed(id)"
          class="pop size-1.5 shrink-0 rounded-full bg-primary"
          :title="t('editor.changed')"
        />
      </component>
    </div>
    <CollapsibleContent v-if="$slots.default">
      <ul class="mt-0.5 ml-2.5 space-y-0.5 border-l pl-[9px] pointer-coarse:ml-3.5">
        <slot />
      </ul>
    </CollapsibleContent>
  </Collapsible>
</template>
