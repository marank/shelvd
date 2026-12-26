<script setup lang="ts">
/** One subject of the account page. */
defineProps<{ title: string; description?: string }>()
</script>

<template>
  <section class="rounded-lg border bg-card">
    <header class="border-b px-4 py-3">
      <h2 class="text-sm font-semibold">{{ title }}</h2>
      <p v-if="description" class="text-xs text-muted-foreground">{{ description }}</p>
    </header>
    <slot />
  </section>
</template>
