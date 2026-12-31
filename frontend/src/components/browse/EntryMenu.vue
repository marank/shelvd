<script setup lang="ts">
import { EllipsisVertical } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

/** The ⋮ of an entry: what can be done with it besides opening it, as menu items. */
defineProps<{ label: string }>()
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <Button variant="ghost" size="icon-sm" :aria-label="label" data-testid="entry-menu">
        <EllipsisVertical />
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" class="w-60"><slot /></DropdownMenuContent>
  </DropdownMenu>
</template>
