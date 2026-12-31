<script setup lang="ts">
import { EllipsisVertical } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { Overview } from '@/api/types'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { SidebarMenuAction } from '@/components/ui/sidebar'
import ViewMenuItems from './ViewMenuItems.vue'

/** The ⋮ menu of a view in the sidebar, in a row that is a `group/view`. */
defineProps<{ view: Overview; libraryId: string }>()
const emit = defineEmits<{ rename: []; delete: [] }>()
const { t } = useI18n()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <SidebarMenuAction
        class="group-hover/view:opacity-100 group-has-focus-visible/view:opacity-100 group-has-aria-expanded/view:opacity-100 md:opacity-0"
        :aria-label="t('explorer.viewActions', { name: view.name })"
        :data-testid="`view-actions-${view.id}`"
      >
        <EllipsisVertical />
      </SidebarMenuAction>
    </DropdownMenuTrigger>
    <DropdownMenuContent side="right" align="start" class="w-56">
      <ViewMenuItems
        :view="view"
        :library-id="libraryId"
        @rename="emit('rename')"
        @delete="emit('delete')"
      />
    </DropdownMenuContent>
  </DropdownMenu>
</template>
