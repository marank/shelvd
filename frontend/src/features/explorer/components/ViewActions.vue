<script setup lang="ts">
import {
  Copy,
  EllipsisVertical,
  Eye,
  EyeOff,
  Pencil,
  TextCursorInput,
  Trash2,
  UserRoundX,
  UsersRound,
} from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { SidebarMenuAction } from '@/components/ui/sidebar'
import type { Overview } from '@/api/types'

/** The ⋮ menu of a view in the sidebar: everything for one's own, for a shared one only
 * what concerns oneself – and ending the sharing, for the library's owner. */
defineProps<{
  view: Overview
  libraryId: string
  role?: string
  canShare: boolean
  canDelete: boolean
}>()
const emit = defineEmits<{ rename: []; share: []; copy: []; hide: []; delete: [] }>()
const { t } = useI18n()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <SidebarMenuAction
        show-on-hover
        :aria-label="t('explorer.viewActions', { name: view.name })"
        :data-testid="`view-actions-${view.id}`"
      >
        <EllipsisVertical />
      </SidebarMenuAction>
    </DropdownMenuTrigger>
    <DropdownMenuContent side="right" align="start" class="w-56">
      <template v-if="view.mine">
        <DropdownMenuItem as-child>
          <RouterLink
            :to="{ name: 'overview-edit', params: { libraryId, overviewId: view.id } }"
            data-testid="sidebar-edit-view"
          >
            <Pencil class="size-4" /> {{ t('actions.edit') }}
          </RouterLink>
        </DropdownMenuItem>
        <DropdownMenuItem data-testid="sidebar-rename-view" @select="emit('rename')">
          <TextCursorInput class="size-4" /> {{ t('explorer.renameView') }}
        </DropdownMenuItem>
      </template>
      <template v-else>
        <DropdownMenuItem data-testid="sidebar-copy-view" @select="emit('copy')">
          <Copy class="size-4" /> {{ t('explorer.keepAsOwn') }}
        </DropdownMenuItem>
        <DropdownMenuItem data-testid="sidebar-hide-view" @select="emit('hide')">
          <component :is="view.hidden ? Eye : EyeOff" class="size-4" />
          {{ t(view.hidden ? 'explorer.unhideView' : 'explorer.hideView') }}
        </DropdownMenuItem>
      </template>
      <DropdownMenuItem
        v-if="view.mine ? canShare || view.shared : role === 'owner'"
        data-testid="sidebar-share-view"
        @select="emit('share')"
      >
        <component :is="view.shared ? UserRoundX : UsersRound" class="size-4" />
        {{ t(view.shared ? 'explorer.unshareView' : 'explorer.shareView') }}
      </DropdownMenuItem>
      <template v-if="view.mine">
        <DropdownMenuSeparator />
        <DropdownMenuItem
          variant="destructive"
          :disabled="!canDelete"
          data-testid="sidebar-delete-view"
          @select="emit('delete')"
        >
          <Trash2 class="size-4" />
          <span class="flex flex-col">
            {{ t('actions.delete') }}
            <span v-if="!canDelete" class="text-[11px] text-muted-foreground">
              {{ t('explorer.lastView') }}
            </span>
          </span>
        </DropdownMenuItem>
      </template>
    </DropdownMenuContent>
  </DropdownMenu>
</template>
