<script setup lang="ts">
import { ArrowDown, ArrowUp, NotebookPen, X } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import EntryMenu from '@/components/browse/EntryMenu.vue'
import { DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'

/** The ⋮ of a game on a list: its note, its place, taking it off. */
defineProps<{
  title: string
  first: boolean
  last: boolean
  /** Only while the list is shown in its own order, places mean something. */
  movable: boolean
  busy: boolean
}>()
const emit = defineEmits<{ note: []; move: [delta: -1 | 1]; remove: [] }>()
const { t } = useI18n()
</script>

<template>
  <EntryMenu :label="t('lists.entryActions', { title })">
    <template v-if="movable">
      <!-- It stays open: a game is rarely moved by one place only. -->
      <DropdownMenuItem
        :disabled="first || busy"
        data-testid="move-up"
        @select.prevent="emit('move', -1)"
      >
        <ArrowUp /> {{ t('lists.moveUp') }}
      </DropdownMenuItem>
      <DropdownMenuItem
        :disabled="last || busy"
        data-testid="move-down"
        @select.prevent="emit('move', 1)"
      >
        <ArrowDown /> {{ t('lists.moveDown') }}
      </DropdownMenuItem>
      <DropdownMenuSeparator />
    </template>
    <DropdownMenuItem data-testid="edit-note" @select="emit('note')">
      <NotebookPen /> {{ t('lists.editNote') }}
    </DropdownMenuItem>
    <DropdownMenuItem
      variant="destructive"
      :disabled="busy"
      data-testid="remove-entry"
      @select="emit('remove')"
    >
      <X /> {{ t('lists.remove') }}
    </DropdownMenuItem>
  </EntryMenu>
</template>
