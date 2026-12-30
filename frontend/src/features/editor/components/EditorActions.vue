<script setup lang="ts">
// What else can be done with the chosen entry, in a column of its own.
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import { cn } from '@/lib/utils'
import type { EditorAction } from '../composables/useEditorActions'

defineProps<{ groups: EditorAction[][] }>()
const { t } = useI18n()
</script>

<template>
  <nav :aria-label="t('editor.actions.title')" data-testid="editor-actions">
    <h3 class="px-2.5 pb-2 font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
      {{ t('editor.actions.title') }}
    </h3>
    <ul
      v-for="group in groups"
      :key="group[0]!.key"
      class="space-y-0.5 not-first-of-type:mt-2 not-first-of-type:border-t not-first-of-type:pt-2"
    >
      <li v-for="action in group" :key="action.key">
        <component
          :is="action.to ? RouterLink : 'button'"
          v-bind="action.to ? { to: action.to } : { type: 'button', disabled: !!action.blocked }"
          :title="action.blocked"
          :class="
            cn(
              'flex w-full items-center gap-2.5 rounded-md px-2.5 py-1.5 text-left text-sm transition-colors hover:bg-muted disabled:pointer-events-none disabled:opacity-50 pointer-coarse:py-2.5',
              action.destructive && 'text-destructive hover:bg-destructive/10',
            )
          "
          :data-testid="action.key"
          @click="action.run?.()"
        >
          <component
            :is="action.icon"
            :class="cn('size-4 shrink-0', !action.destructive && 'text-muted-foreground')"
          />
          {{ action.label }}
        </component>
        <p v-if="action.blocked" class="px-2.5 pb-1 text-xs text-muted-foreground">
          {{ action.blocked }}
        </p>
      </li>
    </ul>
  </nav>
</template>
