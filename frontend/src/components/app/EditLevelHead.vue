<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { LEVELS, type FieldLevel } from '@/lib/itemFields'

/** On top of an edit page about a game, a release or a copy: which of the three it is
 * (icon and words as everywhere, `LEVELS`). */
const props = defineProps<{ level: FieldLevel }>()
const { t } = useI18n()
const meta = computed(() => LEVELS.find((l) => l.key === props.level)!)
</script>

<template>
  <div class="mb-2" data-testid="edit-level">
    <span
      class="inline-flex items-center gap-1.5 rounded-sm border px-1.5 py-0.5 font-mono text-[11px] tracking-wider uppercase"
      :class="
        meta.scope === 'library'
          ? 'border-primary/30 bg-primary/5 text-primary'
          : 'bg-muted text-foreground'
      "
      :data-level="level"
    >
      <component :is="meta.icon" class="size-3.5" />
      {{ t(`levels.${level}`) }} · {{ t(`scopes.${meta.scope}`) }}
    </span>
  </div>
</template>
