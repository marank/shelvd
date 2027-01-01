<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { TermWork } from '../composables/useTermPages'
import { mostColourful } from './mostColourful'

/** Behind the top of a term's page: its games' covers as a slanted wall that fades towards
 * the text, in the light of a colour or of its most colourful cover. Decoration only. */
const props = defineProps<{ works: TermWork[]; color?: string; dimmed?: boolean }>()
const ROWS = 3
const MAX_COLUMNS = 5

const covers = computed(() => props.works.flatMap((w) => (w.cover_url ? [w.cover_url] : [])))
/** Full columns only, from all over the list – a company's early games as well as its late. */
const columns = computed(() => {
  const count = Math.min(MAX_COLUMNS, Math.floor(covers.value.length / ROWS))
  const step = covers.value.length / (count * ROWS)
  return Array.from({ length: count }, (_, column) =>
    Array.from(
      { length: ROWS },
      (_, row) => covers.value[Math.floor((row * count + column) * step)]!,
    ),
  )
})
/** Too few for a wall: they lean side by side. */
const few = computed(() => (columns.value.length < 2 ? covers.value.slice(0, 2) : []))

/** Only of the covers the page shows anyway, so nothing is loaded for it. */
const shown = computed(() => (few.value.length ? covers.value : columns.value.flat()))
const light = ref<string>()
watch(
  () => (props.color ? [] : shown.value),
  async (sources) => {
    const found = await mostColourful(sources)
    if (sources === shown.value) light.value = found
  },
  { immediate: true },
)
</script>

<template>
  <div class="pointer-events-none absolute inset-0 -z-10 overflow-hidden" aria-hidden="true">
    <div class="absolute inset-0 mask-[linear-gradient(black,transparent)]">
      <div
        v-if="color"
        class="size-full opacity-40"
        :style="{
          backgroundImage: `radial-gradient(ellipse at 70% 20%, ${color}, transparent 75%)`,
        }"
      />
      <img
        v-else-if="light"
        :src="light"
        alt=""
        class="arrive size-full scale-125 object-cover opacity-40 blur-3xl saturate-150"
      />
    </div>
    <div
      class="cover-wall arrive absolute inset-0 mask-[linear-gradient(black,transparent)]"
      :class="['opacity-20', !dimmed && '@3xl:opacity-80']"
    >
      <div
        v-if="few.length"
        class="flex h-full items-center justify-end gap-4 pr-8"
        data-testid="term-covers"
      >
        <img
          v-for="src in few"
          :key="src"
          :src="src"
          alt=""
          class="w-40 rotate-8 rounded-lg shadow-lg"
        />
      </div>
      <div
        v-else-if="columns.length"
        class="absolute -top-16 -right-8 left-0 flex rotate-8 items-start gap-3 @3xl:left-[40%]"
        data-testid="term-covers"
      >
        <div
          v-for="(column, i) in columns"
          :key="i"
          class="min-w-0 flex-1 space-y-3"
          :class="i % 2 === 1 && '-mt-16'"
        >
          <img
            v-for="src in column"
            :key="src"
            :src="src"
            alt=""
            class="w-full rounded-lg shadow-lg"
          />
        </div>
      </div>
    </div>
  </div>
</template>
