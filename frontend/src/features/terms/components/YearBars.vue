<script setup lang="ts">
import { useElementSize } from '@vueuse/core'
import { computed, useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import type { TermWork } from '../composables/useTermPages'

/** How many of the games came out in each year, the library's own part in colour. A tap on a
 * year shows only its games, a second one all again. */
const props = defineProps<{
  works: TermWork[]
  owned: (work: TermWork) => boolean
  /** The library the own part is from; without one there is none. */
  library?: string
}>()
const year = defineModel<number | null>({ required: true })
const { t } = useI18n()
/** With less than this there are more gaps than bars, and the covers below say it all. */
const MIN_GAMES = 10
const MIN_YEARS = 5

const bars = computed(() => {
  if (props.works.length < MIN_GAMES) return []
  const counts = new Map<number, { all: number; own: number }>()
  for (const work of props.works) {
    if (!work.year) continue
    const count = counts.get(work.year) ?? { all: 0, own: 0 }
    count.all++
    if (props.owned(work)) count.own++
    counts.set(work.year, count)
  }
  if (counts.size < MIN_YEARS) return []
  const first = Math.min(...counts.keys())
  const last = Math.max(...counts.keys())
  return Array.from({ length: last - first + 1 }, (_, i) => ({
    year: first + i,
    ...(counts.get(first + i) ?? { all: 0, own: 0 }),
  }))
})
const most = computed(() => Math.max(...bars.value.map((b) => b.all)))
const own = computed(() => props.works.filter(props.owned).length)
/** Of the chart's height; the rest is for the figure above the highest bar. */
const share = (count: number) => `${(count / most.value) * 85}%`

const { width } = useElementSize(useTemplateRef('plot'))
/** How wide a year is: whether its figure fits, and every how many years one is named. */
const perYear = computed(() => width.value / bars.value.length)
const counted = computed(() => perYear.value >= String(most.value).length * 7)
const step = computed(() => Math.ceil(40 / (perYear.value || 40)))
/** Counted from the end, so the latest year is always named. */
const isNamed = (index: number) => (bars.value.length - 1 - index) % step.value === 0
function says(bar: { year: number; all: number; own: number }) {
  const games = `${bar.year}: ${t('terms.series.uses', { n: bar.all }, bar.all)}`
  return props.library
    ? `${games}, ${t('terms.timeline.own', { n: bar.own, library: props.library })}`
    : games
}
</script>

<template>
  <figure v-if="bars.length" data-testid="term-years">
    <figcaption class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
      <span class="text-sm font-semibold">{{ t('terms.timeline.title') }}</span>
      <template v-if="library">
        <span class="inline-flex items-center gap-1.5">
          <span class="size-2.5 rounded-xs bg-primary" />
          {{ t('terms.timeline.own', { n: own, library }) }}
        </span>
        <span v-if="works.length > own" class="inline-flex items-center gap-1.5">
          <span class="size-2.5 rounded-xs bg-muted-foreground/40" />
          {{ t('terms.timeline.missing', works.length - own) }}
        </span>
      </template>
    </figcaption>
    <div ref="plot" class="flex h-28 items-stretch gap-0.5 border-b">
      <template v-for="bar in bars" :key="bar.year">
        <button
          v-if="bar.all"
          type="button"
          class="flex min-w-0 flex-1 flex-col justify-end gap-0.5 transition hover:opacity-70 focus-visible:ring-[3px] focus-visible:ring-ring/40 focus-visible:outline-none"
          :class="year !== null && year !== bar.year && 'opacity-40'"
          :title="says(bar)"
          :aria-label="says(bar)"
          :aria-pressed="year === bar.year"
          :data-testid="`term-year-${bar.year}`"
          @click="year = year === bar.year ? null : bar.year"
        >
          <span
            v-if="counted"
            class="tabular text-center font-mono text-[11px] leading-none text-muted-foreground"
            data-testid="term-year-count"
            >{{ bar.all }}</span
          >
          <span
            v-if="bar.all > bar.own"
            class="w-full rounded-t-sm bg-muted-foreground/40"
            :style="{ height: share(bar.all - bar.own) }"
          />
          <span
            v-if="bar.own"
            class="w-full bg-primary"
            :class="bar.all === bar.own && 'rounded-t-sm'"
            :style="{ height: share(bar.own) }"
          />
        </button>
        <span v-else class="min-w-0 flex-1" />
      </template>
    </div>
    <div
      class="tabular mt-1 flex gap-0.5 font-mono text-[11px] text-muted-foreground"
      aria-hidden="true"
    >
      <!-- A name may be wider than its bar: it hangs over on both sides. -->
      <span
        v-for="(bar, i) in bars"
        :key="bar.year"
        class="flex min-w-0 flex-1 justify-center whitespace-nowrap"
        ><template v-if="isNamed(i)">{{ bar.year }}</template></span
      >
    </div>
  </figure>
</template>
