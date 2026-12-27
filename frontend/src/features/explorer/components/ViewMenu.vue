<script setup lang="ts">
import { EllipsisVertical, FilePlus2, Save } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { RouteLocationRaw } from 'vue-router'
import type { Overview } from '@/api/types'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import ViewMenuItems from './ViewMenuItems.vue'

/** The ⋮ menu above the games: what the view's own menu in the sidebar has too, and with
 * unsaved changes – a dot on the button tells – keeping them, in the view or as a new one. */
defineProps<{
  /** Missing in a library without saved views. */
  view?: Overview
  libraryId: string
  dirty: boolean
  saveAsNewTo: RouteLocationRaw
  /** Its name is being changed: the field keeps the focus when the menu closes. */
  renaming: boolean
}>()
const emit = defineEmits<{ save: []; rename: []; delete: [] }>()
const { t } = useI18n()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <Button
        variant="ghost"
        size="icon-sm"
        class="relative"
        :aria-label="
          dirty ? `${t('explorer.viewMenu')} (${t('explorer.unsaved')})` : t('explorer.viewMenu')
        "
        data-testid="view-menu"
      >
        <EllipsisVertical class="size-4" />
        <span
          v-if="dirty"
          class="absolute top-1 right-1 size-2 rounded-full bg-primary"
          data-testid="unsaved-dot"
        />
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent
      align="end"
      class="w-64"
      @close-auto-focus="(event: Event) => renaming && event.preventDefault()"
    >
      <DropdownMenuLabel v-if="view" class="truncate text-xs text-muted-foreground">
        {{ view.name }}
      </DropdownMenuLabel>
      <template v-if="dirty || !view">
        <DropdownMenuItem
          v-if="dirty && view?.mine !== false"
          data-testid="save-view"
          @select="emit('save')"
        >
          <Save class="size-4" /> {{ t('explorer.saveChanges') }}
        </DropdownMenuItem>
        <DropdownMenuItem as-child>
          <RouterLink :to="saveAsNewTo" data-testid="save-as-new">
            <FilePlus2 class="size-4" /> {{ t('explorer.saveAsNew') }}
          </RouterLink>
        </DropdownMenuItem>
        <DropdownMenuSeparator v-if="view" />
      </template>
      <ViewMenuItems
        v-if="view"
        :view="view"
        :library-id="libraryId"
        @rename="emit('rename')"
        @delete="emit('delete')"
      />
    </DropdownMenuContent>
  </DropdownMenu>
</template>
