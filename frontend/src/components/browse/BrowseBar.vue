<script setup lang="ts">
// The controls of a page's head: side by side, on a phone in a drawer. Each sits in a
// `ControlRow`, which names it there.
import { onNarrow } from './narrow'
import BrowseDrawer from './BrowseDrawer.vue'

defineProps<{ changed?: string }>()
const narrow = onNarrow()
</script>

<template>
  <BrowseDrawer v-if="narrow" :changed="changed"><slot /></BrowseDrawer>
  <slot v-else />
</template>
