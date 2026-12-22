<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Release } from '@/api/types'

/** How long the game takes: story, with extras, everything – as bars relative to the
 * longest, with where the figures are from. Nothing without them. */
const props = defineProps<{ release: Release }>()
const { t, n } = useI18n()
const source = computed(() => t(`works.playTimeSource.${props.release.play_times?.source}`))
/** The game at the source the times are from, where that is known. */
const link = computed(() => props.release.facts[props.release.play_times?.source ?? '']?.url)
const rows = computed(() => {
  const times = props.release.play_times
  const list = (['main', 'extra', 'complete'] as const)
    .map((key) => ({ key, hours: Number(times?.[key] ?? 0) }))
    .filter((row) => row.hours > 0)
  const max = Math.max(...list.map((row) => row.hours), 1)
  return list.map((row) => ({ ...row, width: `${Math.max(4, (row.hours / max) * 100)}%` }))
})
</script>

<template>
  <div v-if="rows.length" class="rounded-lg border bg-card p-3" data-testid="play-time-bars">
    <p
      class="mb-2 flex justify-between gap-2 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
    >
      <span>{{ t('works.playTime') }}</span>
      <span data-testid="play-time-source">
        <a v-if="link" :href="link" target="_blank" rel="noopener" class="hover:text-foreground">{{
          source
        }}</a>
        <template v-else>{{ source }}</template>
      </span>
    </p>
    <div class="grid grid-cols-[auto_1fr_auto] items-center gap-x-3 gap-y-1.5 text-xs">
      <template v-for="row in rows" :key="row.key">
        <span class="text-muted-foreground">{{ t(`works.playTimes.${row.key}`) }}</span>
        <span class="h-1.5 rounded-full bg-muted">
          <span class="block h-full rounded-full bg-primary" :style="{ width: row.width }" />
        </span>
        <span class="tabular text-right font-mono"
          >{{ n(row.hours, { maximumFractionDigits: 1 }) }} h</span
        >
      </template>
    </div>
  </div>
</template>
