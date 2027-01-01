<script setup lang="ts">
import { EllipsisVertical, FilePlus2, Save } from '@lucide/vue'
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { RouteLocationRaw } from 'vue-router'
import type { Overview } from '@/api/types'
import ControlRow from '@/components/browse/ControlRow.vue'
import { useDrawer } from '@/components/browse/drawer'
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
 * unsaved changes – a dot on the button tells – keeping them, in the view or as a new one. In
 * a phone's drawer those are buttons of their own. */
const props = defineProps<{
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
const drawer = useDrawer()
/** What goes on above the page – its name, a question – has to wait for the drawer to close. */
const after = (action: () => void) => (drawer ? drawer.close(action) : action())
// Duplicated, the copy is what one sees now.
watch(
  () => props.view?.id,
  () => drawer?.close(),
)
</script>

<template>
  <ControlRow v-if="!drawer || view" :label="t('explorer.viewMenu')">
    <DropdownMenu>
      <DropdownMenuTrigger as-child>
        <Button
          :variant="drawer ? 'outline' : 'ghost'"
          :size="drawer ? 'sm' : 'icon-sm'"
          :class="drawer ? 'h-8 max-w-56 gap-1 text-xs' : 'relative'"
          :aria-label="
            dirty ? `${t('explorer.viewMenu')} (${t('explorer.unsaved')})` : t('explorer.viewMenu')
          "
          data-testid="view-menu"
        >
          <span v-if="drawer" class="truncate">{{ view?.name }}</span>
          <EllipsisVertical class="size-4" />
          <span
            v-if="dirty && !drawer"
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
        <template v-if="!drawer && (dirty || !view)">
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
          @rename="after(() => emit('rename'))"
          @delete="after(() => emit('delete'))"
        />
      </DropdownMenuContent>
    </DropdownMenu>
  </ControlRow>
  <div v-if="drawer && (dirty || !view)" class="mt-2 grid gap-2 border-t pt-4">
    <Button
      v-if="dirty && view?.mine !== false"
      data-testid="save-view"
      @click="after(() => emit('save'))"
    >
      <Save class="size-4" /> {{ t('explorer.saveChanges') }}
    </Button>
    <Button as-child variant="outline">
      <RouterLink :to="saveAsNewTo" data-testid="save-as-new">
        <FilePlus2 class="size-4" /> {{ t('explorer.saveAsNew') }}
      </RouterLink>
    </Button>
  </div>
</template>
