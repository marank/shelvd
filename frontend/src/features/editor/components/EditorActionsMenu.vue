<script setup lang="ts">
// The same as the column of actions, where there is no room for one.
import { EllipsisVertical } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { EditorAction } from '../composables/useEditorActions'

defineProps<{ groups: EditorAction[][] }>()
const { t } = useI18n()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <Button
        type="button"
        size="icon"
        variant="outline"
        :aria-label="t('editor.actions.title')"
        data-testid="editor-actions-menu"
      >
        <EllipsisVertical class="size-4" />
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" class="w-60">
      <template v-for="(group, i) in groups" :key="group[0]!.key">
        <DropdownMenuSeparator v-if="i" />
        <template v-for="action in group" :key="action.key">
          <DropdownMenuItem v-if="action.to" as-child>
            <RouterLink :to="action.to" :data-testid="`menu-${action.key}`">
              <component :is="action.icon" class="size-4" /> {{ action.label }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem
            v-else
            :variant="action.destructive ? 'destructive' : 'default'"
            :disabled="!!action.blocked"
            :data-testid="`menu-${action.key}`"
            @select="action.run?.()"
          >
            <component :is="action.icon" class="size-4" />
            <span>
              {{ action.label }}
              <span v-if="action.blocked" class="block text-xs">{{ action.blocked }}</span>
            </span>
          </DropdownMenuItem>
        </template>
      </template>
    </DropdownMenuContent>
  </DropdownMenu>
</template>
