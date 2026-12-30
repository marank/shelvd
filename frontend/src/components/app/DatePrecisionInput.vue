<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import type { Release } from '@/api/types'
import { formatReleaseDate, PRECISIONS, type Precision } from '@/lib/releaseDate'
import { cn } from '@/lib/utils'

/**
 * A release date with precision, in one box: how exact it is known on the left ("day",
 * "month", "quarter" …), beside it just what that needs. Emits the first day of the period as release_date.
 */
const model = defineModel<{
  release_precision: Release['release_precision']
  release_date: string | null
}>({ required: true })
/** What counts while there is no date (a release shows its game's year). */
const props = defineProps<{ placeholder?: string }>()
const { t, locale } = useI18n()

const year = computed(
  () =>
    Number(model.value.release_date?.slice(0, 4)) ||
    Number(props.placeholder) ||
    new Date().getFullYear(),
)
const month = computed(() => Number(model.value.release_date?.slice(5, 7)) || 1)

function iso(y: number, m: number, d = 1): string {
  return `${String(y).padStart(4, '0')}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
}

function set(patch: Partial<typeof model.value>) {
  model.value = { ...model.value, ...patch }
}

function setPrecision(precision: Precision) {
  const date =
    precision === 'tba' ? null : (model.value.release_date ?? iso(year.value, month.value))
  set({ release_precision: precision, release_date: date })
}

const years = computed(() => {
  const now = new Date().getFullYear()
  return Array.from({ length: now + 6 - 1970 }, (_, i) => now + 5 - i)
})
const months = computed(() =>
  Array.from({ length: 12 }, (_, i) =>
    new Intl.DateTimeFormat(locale.value, { month: 'long' }).format(new Date(2000, i, 1)),
  ),
)
/** Quarters or halves of the year, each by its first month. */
const parts = computed(() => {
  if (model.value.release_precision === 'quarter')
    return [1, 4, 7, 10].map((first, i) => ({ first, last: first + 2, label: `Q${i + 1}` }))
  if (model.value.release_precision === 'half')
    return [1, 7].map((first, i) => ({ first, last: first + 5, label: `H${i + 1}` }))
  return []
})
/** The week's number; its year stands in the date beside it. */
const week = computed(() =>
  model.value.release_precision === 'week'
    ? formatReleaseDate(model.value, locale.value).replace(/ \d+$/, '')
    : '',
)
/** What sits in the box has no frame of its own. */
const bare =
  'h-auto! rounded-none py-0 border-0 bg-transparent shadow-none focus-visible:ring-0 dark:bg-transparent'
</script>

<template>
  <div
    data-slot="input-box"
    data-testid="date-precision-input"
    class="flex min-h-8 w-full overflow-hidden rounded-lg border border-input bg-transparent text-sm transition-colors has-focus-visible:border-ring has-focus-visible:ring-3 has-focus-visible:ring-ring/50 pointer-coarse:min-h-10 dark:bg-input/30"
  >
    <!-- eslint-disable-next-line vuejs-accessibility/form-control-has-label -- the trigger carries the label -->
    <Select
      :model-value="model.release_precision"
      @update:model-value="(v) => setPrecision(v as Precision)"
    >
      <SelectTrigger
        :class="
          cn(
            bare,
            'w-26 shrink-0 border-r bg-muted/60 hover:bg-muted dark:bg-muted/60 dark:hover:bg-muted',
          )
        "
        :aria-label="t('dates.precision')"
        data-testid="date-precision"
      >
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectItem v-for="p in PRECISIONS" :key="p" :value="p" :data-testid="`precision-${p}`">
          {{ t(`dates.precisions.${p}`) }}
        </SelectItem>
      </SelectContent>
    </Select>

    <div class="flex min-w-0 flex-1 flex-wrap items-stretch">
      <template v-if="['day', 'week'].includes(model.release_precision)">
        <!-- A date field has no placeholder of its own: it lies on the empty, unfocused one. -->
        <span class="relative flex min-w-28 flex-1">
          <Input
            type="date"
            :class="
              cn(
                bare,
                'peer w-full self-stretch',
                placeholder && !model.release_date && 'not-focus:text-transparent',
              )
            "
            data-testid="date-start"
            :aria-label="t('dates.start')"
            :model-value="model.release_date ?? ''"
            @update:model-value="(v) => set({ release_date: String(v) || null })"
          />
          <span
            v-if="placeholder && !model.release_date"
            class="pointer-events-none absolute inset-y-0 left-2.5 flex items-center text-base text-muted-foreground peer-focus:hidden md:text-sm"
            data-testid="date-placeholder"
            >{{ placeholder }}</span
          >
        </span>
        <span v-if="week" class="flex items-center pr-3 whitespace-nowrap text-muted-foreground">{{
          week
        }}</span>
      </template>
      <span
        v-else-if="model.release_precision === 'tba'"
        class="self-center truncate px-2.5 text-muted-foreground"
        >{{ t('dates.tbaHint') }}</span
      >
      <template v-else>
        <!-- eslint-disable vuejs-accessibility/form-control-has-label -- the triggers carry the labels -->
        <Select
          v-if="model.release_precision === 'month'"
          :model-value="month"
          @update:model-value="(v) => set({ release_date: iso(year, Number(v)) })"
        >
          <SelectTrigger
            :class="cn(bare, 'min-w-0 flex-1')"
            :aria-label="t('dates.month')"
            data-testid="date-month"
          >
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem v-for="(name, i) in months" :key="i" :value="i + 1">{{ name }}</SelectItem>
          </SelectContent>
        </Select>
        <div
          v-else-if="parts.length"
          class="flex flex-1 items-center gap-0.5 px-1"
          role="group"
          :aria-label="t(`dates.precisions.${model.release_precision}`)"
        >
          <button
            v-for="part in parts"
            :key="part.label"
            type="button"
            class="h-6 flex-1 rounded-md text-xs transition-colors outline-none focus-visible:ring-2 focus-visible:ring-ring pointer-coarse:h-8"
            :class="
              month >= part.first && month <= part.last
                ? 'bg-primary/15 font-medium text-primary'
                : 'text-muted-foreground hover:bg-muted hover:text-foreground'
            "
            :aria-pressed="month >= part.first && month <= part.last"
            :data-testid="`date-part-${part.label}`"
            @click="set({ release_date: iso(year, part.first) })"
          >
            {{ part.label }}
          </button>
        </div>
        <Select
          :model-value="year"
          @update:model-value="(v) => set({ release_date: iso(Number(v), month) })"
        >
          <SelectTrigger
            :class="cn(bare, model.release_precision === 'year' ? 'flex-1' : 'w-20 border-l')"
            :aria-label="t('fields.year')"
            data-testid="date-year"
          >
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem v-for="y in years" :key="y" :value="y">{{ y }}</SelectItem>
          </SelectContent>
        </Select>
        <!-- eslint-enable vuejs-accessibility/form-control-has-label -->
      </template>
    </div>
  </div>
</template>
