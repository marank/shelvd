<script setup lang="ts">
// The way around the editor: the search and the tree, beside the fields. On phones one line
// that stays in reach – where one is in the tree; a tap unfolds it.
import { ChevronDown } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { cn } from '@/lib/utils'
import { useEditor } from '../composables/useEditor'
import EditorTree from './EditorTree.vue'
import FieldFinder from './FieldFinder.vue'

const { t } = useI18n()
const editor = useEditor()
const unfolded = ref(false)
const searching = ref(false)
const path = computed(() => {
  const release = editor.release.value
  const at = editor.level.value
  return [
    t('levels.work'),
    at !== 'work' && release && (release.platform.short_name || release.platform.name),
    at === 'item' && t('levels.item'),
  ].filter(Boolean)
})
</script>

<template>
  <div
    class="sticky top-0 z-20 -mx-4 -mt-4 border-b bg-background px-4 py-2 md:-mx-6 md:px-6 lg:top-4 lg:mx-0 lg:mt-0 lg:border-0 lg:p-0"
  >
    <div class="flex items-center gap-2">
      <button
        type="button"
        :class="
          cn(
            'flex min-w-0 flex-1 items-center gap-2 rounded-md border px-3 py-1.5 text-left text-sm font-medium pointer-coarse:py-2 lg:hidden',
            searching && 'hidden',
          )
        "
        :aria-expanded="unfolded"
        data-testid="tree-toggle"
        @click="unfolded = !unfolded"
      >
        <span class="min-w-0 flex-1 truncate">{{ path.join(' › ') }}</span>
        <ChevronDown :class="cn('size-4 transition-transform', unfolded && 'rotate-180')" />
      </button>
      <FieldFinder v-if="!editor.simple.value" v-model:searching="searching" />
    </div>
    <EditorTree
      :class="
        cn(
          'mt-2 max-h-[60dvh] overflow-y-auto lg:mt-4 lg:block lg:max-h-[calc(100dvh-12rem)]',
          unfolded ? 'unfold' : 'hidden',
        )
      "
      @pick="unfolded = false"
    />
  </div>
</template>
