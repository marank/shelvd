<script setup lang="ts">
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar'
import AppSidebar from '@/components/app/AppSidebar.vue'
import AppTopbar from '@/components/app/AppTopbar.vue'
import ResizeHandle from '@/components/app/ResizeHandle.vue'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { SIDEBAR_DEFAULT, useUiStore } from '@/stores/ui'

const ui = useUiStore()
// The assistant speaks about a library; in the catalog there is none.
const { id: libraryId } = useCurrentLibrary()
const { t } = useI18n()
const dragging = ref(false)
const style = computed(() => ({ '--sidebar-width': `${ui.sidebarWidth}px` }))

// The add dialog (search, scanner) isn't needed at startup: loaded when first opened and
// kept mounted afterwards, so its state survives closing and reopening.
const AddItemDialog = defineAsyncComponent(
  () => import('@/features/add/components/AddItemDialog.vue'),
)
const addLoaded = ref(ui.addOpen)
// The same goes for the assistant: its panel comes with the first click on the wand.
const AssistantPanel = defineAsyncComponent(
  () => import('@/features/assistant/components/AssistantPanel.vue'),
)
const assistantLoaded = ref(false)
// And for the search of its own on phones.
const SearchPanel = defineAsyncComponent(
  () => import('@/features/explorer/components/SearchPanel.vue'),
)
const searchLoaded = ref(false)
watch(
  () => ui.searchOpen,
  (open) => open && (searchLoaded.value = true),
)
watch(
  () => ui.assistantOpen,
  (open) => open && (assistantLoaded.value = true),
)
watch(
  () => ui.addOpen,
  (open) => open && (addLoaded.value = true),
)
</script>

<template>
  <!-- While dragging, the sidebar follows the pointer without its width animation. -->
  <SidebarProvider
    :style="style"
    :class="
      dragging &&
      '**:data-[slot=sidebar-container]:transition-none **:data-[slot=sidebar-gap]:transition-none'
    "
  >
    <AppSidebar>
      <ResizeHandle
        v-model="ui.sidebarWidth"
        edge="right"
        :min="200"
        :max="480"
        :default-width="SIDEBAR_DEFAULT"
        :label="t('layout.resizeSidebar')"
        @dragging="(value) => (dragging = value)"
      />
    </AppSidebar>
    <!-- Fixed to the viewport: each column scrolls by itself, the page never does. -->
    <SidebarInset class="h-svh min-w-0 overflow-hidden">
      <AppTopbar />
      <!-- Clipped: the assistant slides in from beyond the edge. -->
      <div class="relative flex min-h-0 flex-1 overflow-clip">
        <div class="page flex min-h-0 min-w-0 flex-1 flex-col overflow-y-auto">
          <slot />
        </div>
        <Transition name="pane">
          <AssistantPanel v-if="assistantLoaded" v-show="ui.assistantOpen && libraryId" />
        </Transition>
      </div>
    </SidebarInset>
    <SearchPanel v-if="searchLoaded" v-show="ui.searchOpen" />
    <AddItemDialog v-if="addLoaded" />
  </SidebarProvider>
</template>
