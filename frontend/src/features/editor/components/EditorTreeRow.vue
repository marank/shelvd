<script setup lang="ts">
// One line of the editor's tree: leads to its branch, says whether it is chosen or changed.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { RouteLocationRaw } from 'vue-router'
import { cn } from '@/lib/utils'
import { useEditor } from '../composables/useEditor'

const props = defineProps<{ id: string; to: RouteLocationRaw }>()
const { t } = useI18n()
const editor = useEditor()
const active = computed(() => editor.ids.value[editor.level.value] === props.id)
</script>

<template>
  <RouterLink
    replace
    :to="to"
    :class="
      cn(
        'flex w-full min-w-0 items-center gap-2.5 px-2.5 py-2 text-left text-sm hover:bg-muted',
        active && 'bg-primary/10 text-primary hover:bg-primary/15',
      )
    "
    :aria-current="active ? 'true' : undefined"
  >
    <slot />
    <span
      v-if="editor.changed(id)"
      class="ml-auto size-1.5 shrink-0 rounded-full bg-primary"
      :title="t('editor.changed')"
    />
  </RouterLink>
</template>
