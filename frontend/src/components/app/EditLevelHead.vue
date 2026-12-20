<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { RouteLocationRaw } from 'vue-router'
import { LEVELS, type FieldLevel } from '@/lib/itemFields'

export interface EditLevelStep {
  level: FieldLevel
  /** The level's own edit page; none for the one being edited. */
  to?: RouteLocationRaw
}

/** On top of an edit page of a game, a release or a copy: which of the three is being
 * edited (icon and words as everywhere, `LEVELS`) and the
 * way to the other levels' edit pages for those who may edit them. */
const props = defineProps<{
  level: FieldLevel
  /** The levels one may edit from here, this one included. */
  steps?: EditLevelStep[]
}>()
const { t } = useI18n()
const meta = computed(() => LEVELS.find((l) => l.key === props.level)!)
const icon = (level: FieldLevel) => LEVELS.find((l) => l.key === level)!.icon
const others = computed(() => (props.steps ?? []).some((s) => s.level !== props.level && s.to))
// Game › release › copy: from what is shared by most to the single copy.
const ordered = computed(() =>
  [...LEVELS].reverse().flatMap((l) => (props.steps ?? []).filter((s) => s.level === l.key)),
)
</script>

<template>
  <div class="mb-2 flex flex-wrap items-center gap-x-3 gap-y-2" data-testid="edit-level">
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
    <nav
      v-if="others"
      class="ml-auto inline-flex rounded-md border p-0.5 text-xs"
      :aria-label="t('levels.edit.switch')"
      data-testid="edit-level-switch"
    >
      <template v-for="step in ordered" :key="step.level">
        <span
          v-if="step.level === level"
          class="inline-flex items-center gap-1 rounded-sm bg-muted px-2 py-1 font-medium"
          aria-current="page"
        >
          <component :is="icon(step.level)" class="size-3.5" />
          {{ t(`levels.${step.level}`) }}
        </span>
        <RouterLink
          v-else-if="step.to"
          :to="step.to"
          class="inline-flex items-center gap-1 rounded-sm px-2 py-1 text-muted-foreground hover:bg-muted/60 hover:text-foreground"
          :title="t(`levels.edit.go.${step.level}`)"
          :data-testid="`edit-level-${step.level}`"
        >
          <component :is="icon(step.level)" class="size-3.5" />
          {{ t(`levels.${step.level}`) }}
        </RouterLink>
      </template>
    </nav>
  </div>
</template>
