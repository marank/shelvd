<script setup lang="ts">
// The fields of one level: which it is, which entry, how far a change reaches – and folded
// in unless it's the one somebody came for.
import { ChevronDown, Lock } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { LEVELS, type FieldLevel } from '@/lib/itemFields'
import { cn } from '@/lib/utils'
import { useEditor } from '../composables/useEditor'

const props = defineProps<{ level: FieldLevel; title: string; reach: string; locked?: boolean }>()
const { t } = useI18n()
const editor = useEditor()
const meta = computed(() => LEVELS.find((l) => l.key === props.level)!)
const open = computed({
  get: () => editor.open[props.level],
  set: (value) => (editor.open[props.level] = value),
})
const count = computed(
  () => editor.changes.value.find((c) => c.id === editor.ids.value[props.level])?.fields.length,
)
</script>

<template>
  <section
    :class="
      cn('@container rounded-xl border bg-card', meta.scope === 'library' && 'border-primary/40')
    "
    :data-testid="`editor-${level}`"
  >
    <h2>
      <button
        type="button"
        class="flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left hover:bg-muted/50"
        :aria-expanded="open"
        :data-testid="`toggle-${level}`"
        @click="open = !open"
      >
        <span
          :class="
            cn(
              'grid size-9 shrink-0 place-items-center rounded-lg',
              meta.scope === 'library'
                ? 'bg-primary/10 text-primary'
                : 'bg-muted text-muted-foreground',
            )
          "
        >
          <component :is="meta.icon" class="size-4" />
        </span>
        <span class="min-w-0 flex-1">
          <span class="flex items-baseline gap-2">
            <span
              class="shrink-0 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
              >{{ t(`levels.${level}`) }}</span
            >
            <span class="truncate text-sm font-semibold">{{ title }}</span>
          </span>
          <span class="block text-xs text-muted-foreground" :data-testid="`reach-${level}`">{{
            reach
          }}</span>
        </span>
        <span
          v-if="count"
          class="shrink-0 rounded-sm bg-primary/10 px-1.5 py-0.5 text-xs text-primary"
          >{{ t('editor.changes', { n: count }, count) }}</span
        >
        <Lock
          v-if="locked"
          class="size-4 shrink-0 text-muted-foreground"
          :aria-label="t('editor.locked')"
        />
        <ChevronDown
          :class="
            cn('size-4 shrink-0 text-muted-foreground transition-transform', !open && '-rotate-90')
          "
        />
      </button>
    </h2>
    <div v-if="open" class="unfold border-t p-4">
      <div class="grid grid-cols-1 items-start gap-x-6 gap-y-5 @xl:grid-cols-2">
        <slot />
      </div>
      <div v-if="$slots.actions" class="mt-5 flex flex-wrap gap-2 border-t pt-3">
        <slot name="actions" />
      </div>
    </div>
  </section>
</template>
