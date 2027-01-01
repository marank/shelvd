<script setup lang="ts">
import { X } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { openCatalog } from '@/features/library/composables/useCurrentLibrary'
import { cn } from '@/lib/utils'
import { entryId, type TermWork } from '../composables/useTermPages'
import TermWorkCard from './TermWorkCard.vue'
import YearBars from './YearBars.vue'

/** The games of a term or platform, or the library's copies of them: when they came out, then
 * their covers – sorted, narrowed to a year. The slot narrows them before they get here. */
const props = defineProps<{
  works: TermWork[]
  /** The library whose copies they are; without one they are the catalog's games. */
  library?: string
  pending?: boolean
  /** Said when the catalog has no game at all. */
  unused: string
  testid: string
}>()
const { t } = useI18n()
const sort = ref<'year' | 'title'>('year')
const picked = ref<number | null>(null)
/** The picked year, as long as one of these games is from it. */
const year = computed({
  get: () => (props.works.some((w) => w.year === picked.value) ? picked.value : null),
  set: (value) => (picked.value = value),
})

const collator = new Intl.Collator(undefined, { sensitivity: 'base', numeric: true })
const shown = computed(() =>
  props.works
    .filter((w) => !year.value || w.year === year.value)
    .sort((a, b) =>
      sort.value === 'title'
        ? collator.compare(a.title, b.title)
        : (a.year ?? 9999) - (b.year ?? 9999),
    ),
)
</script>

<template>
  <YearBars v-model="year" :works="works" />
  <section :data-testid="`${testid}-games`">
    <div class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-2">
      <h2 class="flex items-baseline gap-2 text-xl font-bold tracking-tight">
        {{ t(library ? 'terms.copies' : 'terms.games') }}
        <span class="tabular font-mono text-xs font-normal text-muted-foreground">{{
          shown.length
        }}</span>
      </h2>
      <Button
        v-if="year"
        variant="secondary"
        size="sm"
        class="tabular font-mono"
        :aria-label="t('terms.timeline.all')"
        data-testid="term-year-clear"
        @click="year = null"
      >
        {{ year }} <X class="size-3.5" />
      </Button>
      <slot />
      <div class="ml-auto flex items-center gap-4">
        <div class="inline-flex rounded-md border p-0.5" role="group">
          <button
            v-for="s in ['year', 'title'] as const"
            :key="s"
            type="button"
            :aria-pressed="sort === s"
            :data-testid="`${testid}-sort-${s}`"
            :class="
              cn(
                'rounded-sm px-2 py-0.5 text-xs text-muted-foreground transition hover:text-foreground pointer-coarse:py-2',
                sort === s && 'bg-accent text-foreground',
              )
            "
            @click="sort = s"
          >
            {{ t(`terms.sort.${s}`) }}
          </button>
        </div>
      </div>
    </div>
    <div v-if="pending" class="grid grid-cols-4 gap-2">
      <Skeleton v-for="i in 4" :key="i" class="aspect-[3/4] rounded-md" />
    </div>
    <div
      v-else-if="shown.length"
      class="rise grid grid-cols-[repeat(auto-fill,minmax(6.5rem,1fr))] items-end gap-x-1 gap-y-3 @2xl:grid-cols-[repeat(auto-fill,minmax(8.5rem,1fr))] @2xl:gap-x-2 @2xl:gap-y-4"
    >
      <TermWorkCard v-for="work in shown" :key="entryId(work)" :work="work" />
    </div>
    <div
      v-else
      class="flex flex-wrap items-center gap-3 rounded-lg border border-dashed p-4 text-sm text-muted-foreground"
      :data-testid="`${testid}-unused`"
    >
      {{ library ? t('terms.noneInLibrary', { library }) : unused }}
      <Button
        v-if="library"
        size="sm"
        variant="outline"
        data-testid="show-in-catalog"
        @click="openCatalog"
      >
        {{ t('terms.showInCatalog') }}
      </Button>
    </div>
  </section>
</template>
