<script setup lang="ts">
// The folders of the level the explorer is on. Their heading folds them away
// (remembered): on a phone they would otherwise push the games off the first screen.
import { ChevronRight, Folder } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { GroupNode, Platform } from '@/api/types'
import PlatformIcon from '@/components/app/PlatformIcon.vue'
import { useGroupLabel } from '@/lib/labels'
import { useUiStore } from '@/stores/ui'

const props = defineProps<{ nodes: GroupNode[]; platforms: Platform[] }>()
const emit = defineEmits<{ open: [key: string] }>()
const { t } = useI18n()
const label = useGroupLabel()
const ui = useUiStore()

/** A platform's folder shows its icon. */
const platformOf = (node: GroupNode) =>
  node.field === 'platform.name' ? props.platforms.find((p) => p.id === node.key) : undefined
</script>

<template>
  <section>
    <h2 class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
      <button
        type="button"
        class="group/fold flex items-center gap-1 rounded-sm tracking-wider uppercase pointer-coarse:py-2 hover:text-foreground focus-visible:ring-[3px] focus-visible:ring-ring/40 focus-visible:outline-none"
        :aria-expanded="ui.foldersOpen"
        data-testid="folders-toggle"
        @click="ui.foldersOpen = !ui.foldersOpen"
      >
        <ChevronRight
          class="size-3.5 transition-transform"
          :class="ui.foldersOpen && 'rotate-90'"
        />
        {{ t('explorer.folders', { n: nodes.length }) }}
      </button>
    </h2>
    <div
      v-if="ui.foldersOpen"
      class="unfold mt-2 grid grid-cols-2 gap-1.5 sm:grid-cols-[repeat(auto-fill,minmax(12rem,1fr))]"
    >
      <button
        v-for="node in nodes"
        :key="node.key"
        type="button"
        data-testid="folder"
        class="group/folder flex min-w-0 items-center gap-2 rounded-md border bg-card px-2.5 py-1.5 text-left text-sm transition active:scale-[0.98] pointer-coarse:py-2 hover:border-primary/40 hover:bg-accent/40 focus-visible:ring-[3px] focus-visible:ring-ring/40 focus-visible:outline-none"
        @click="emit('open', node.key)"
      >
        <PlatformIcon
          v-if="platformOf(node)"
          :platform="platformOf(node)!"
          fallback="symbol"
          class="size-4"
        />
        <Folder
          v-else
          class="size-4 shrink-0 text-muted-foreground group-hover/folder:text-primary"
        />
        <span
          class="min-w-0 flex-1 truncate font-medium"
          :class="node.key === 'none' && 'text-muted-foreground italic'"
        >
          <!-- Two folders share a phone's width: "Nintendo Switch 2" would be cut off there. -->
          <span v-if="platformOf(node)?.short_name" class="sm:hidden">{{
            platformOf(node)!.short_name
          }}</span>
          <span :class="platformOf(node)?.short_name && 'max-sm:hidden'">{{
            label(node.field, node.key, node.label)
          }}</span>
        </span>
        <span class="tabular font-mono text-[11px] text-muted-foreground">
          <span aria-hidden="true">{{ node.count }}</span>
          <span class="sr-only">{{ t('common.items', { n: node.count }, node.count) }}</span>
        </span>
      </button>
    </div>
  </section>
</template>
