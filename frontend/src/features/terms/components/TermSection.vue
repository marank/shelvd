<script setup lang="ts">
import TermChips from '@/components/app/TermChips.vue'

/** Other terms under a small heading; nothing without any. */
defineProps<{ title: string; terms: InstanceType<typeof TermChips>['$props']['terms'] }>()
</script>

<template>
  <section v-if="terms.length">
    <h2 class="mb-2 font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
      {{ title }}
    </h2>
    <TermChips :terms="terms" />
  </section>
</template>
