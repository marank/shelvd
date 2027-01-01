<script setup lang="ts">
import { useDrawer } from './drawer'

/** A control of a page's head; in the drawer a line with its name. */
defineProps<{ label: string }>()
const drawer = useDrawer()
</script>

<template>
  <div v-if="drawer" class="flex min-h-11 items-center justify-between gap-4">
    <span class="shrink-0 text-sm">{{ label }}</span>
    <div class="flex min-w-0 items-center gap-1.5"><slot /></div>
  </div>
  <slot v-else />
</template>
