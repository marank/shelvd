<script setup lang="ts">
// Fields of a level that belong together: a section that folds in and out. Folded in it says
// what is in it; on phones all of them start that way.
import { ChevronRight } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Collapsible, CollapsibleContent } from '@/components/ui/collapsible'
import type { FieldLevel } from '@/lib/itemFields'
import { cn } from '@/lib/utils'
import { useEditor } from '../composables/useEditor'
import { useFieldSummary } from '../composables/useFieldSummary'
import { groupFields } from '../fields'
import InheritedMark from './InheritedMark.vue'

const props = defineProps<{ level: FieldLevel; name: string }>()
const { t } = useI18n()
const editor = useEditor()
const summarize = useFieldSummary()
const fields = computed(() => groupFields(props.level, props.name))
const open = computed(() => editor.isOpen(props.level, props.name))
const changed = computed(() => editor.groupChanged(props.level, props.name))
const summary = computed(() => (open.value ? '' : summarize(props.level, fields.value)))
</script>

<template>
  <Collapsible as="section" :open="open" class="@container" :data-group="`${level}.${name}`">
    <h3 class="border-b border-foreground/20">
      <button
        type="button"
        class="flex w-full items-center gap-1.5 py-2 text-left pointer-coarse:py-2.5"
        :aria-expanded="open"
        :data-testid="`group-${level}-${name}`"
        @click="editor.toggle(level, name)"
      >
        <ChevronRight
          :class="
            cn(
              'size-5 shrink-0 text-muted-foreground motion-safe:transition-transform',
              open && 'rotate-90',
            )
          "
        />
        <span class="flex min-w-0 flex-1 flex-col sm:flex-row sm:items-baseline sm:gap-3">
          <span class="flex shrink-0 items-center gap-1.5 text-base font-bold">
            {{ t(`editor.groups.${level}.${name}`) }}
            <span
              v-if="changed"
              class="pop size-1.5 rounded-full bg-primary"
              :title="t('editor.changed')"
            />
          </span>
          <span
            v-if="!open"
            class="truncate text-xs font-normal text-muted-foreground"
            :data-testid="`summary-${level}-${name}`"
            >{{ summary || t('editor.empty') }}</span
          >
        </span>
        <InheritedMark v-if="fields.length === 1" :level="level" :name="fields[0]!" />
      </button>
    </h3>
    <CollapsibleContent>
      <div class="grid grid-cols-1 items-start gap-x-6 gap-y-5 pt-4 pb-6 @lg:grid-cols-2">
        <slot />
      </div>
    </CollapsibleContent>
  </Collapsible>
</template>
