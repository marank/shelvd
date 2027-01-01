<script setup lang="ts">
import { Gamepad2, Star } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { COLUMN_HEAD } from './columnHead'

/** The explorer's column without a copy: the same shape as with one (`CopyColumn`), drawn
 * faintly – while it loads, or with a word on how to select one. */
defineProps<{ loading?: boolean }>()
const { t } = useI18n()
const bar = 'rounded bg-muted'
</script>

<template>
  <div
    class="@container space-y-6"
    :class="loading && 'motion-safe:animate-pulse'"
    :data-testid="loading ? 'detail-loading' : 'detail-empty'"
  >
    <div :class="COLUMN_HEAD">
      <div
        class="grid aspect-[5/7] w-full place-items-center self-start rounded-md border border-dashed bg-muted/40 @sm:row-span-2"
        aria-hidden="true"
      >
        <Gamepad2 class="size-10 text-muted-foreground/40" />
      </div>
      <div class="min-w-0 space-y-2">
        <template v-if="loading">
          <div class="h-6 w-4/5" :class="bar" />
          <div class="h-5 w-1/3" :class="bar" />
        </template>
        <template v-else>
          <h2 class="text-xl leading-tight font-bold tracking-tight @xl:text-2xl">
            {{ t('explorer.noSelection') }}
          </h2>
          <p class="text-sm text-muted-foreground">{{ t('explorer.keyboardHint') }}</p>
        </template>
      </div>
      <div class="col-span-2 min-w-0 space-y-3 @sm:col-span-1 @sm:self-end" aria-hidden="true">
        <div class="flex gap-1 text-muted-foreground/30">
          <span v-for="star in 10" :key="star"><Star class="size-4" /></span>
        </div>
        <div class="h-9 rounded-md border border-dashed" />
      </div>
    </div>
    <div class="space-y-6" aria-hidden="true">
      <div class="flex gap-6">
        <div v-for="figure in 2" :key="figure" class="space-y-2">
          <div class="h-2.5 w-20" :class="bar" />
          <div class="h-5 w-14" :class="bar" />
        </div>
      </div>
      <div class="space-y-2.5">
        <div v-for="line in 3" :key="line" class="h-3 last:w-2/3" :class="bar" />
      </div>
      <div class="divide-y divide-border/60">
        <div v-for="row in 6" :key="row" class="flex gap-4 py-3">
          <div class="w-32 shrink-0 @sm:w-40"><div class="h-2.5 w-20" :class="bar" /></div>
          <div class="h-2.5 w-1/3" :class="bar" />
        </div>
      </div>
    </div>
  </div>
</template>
