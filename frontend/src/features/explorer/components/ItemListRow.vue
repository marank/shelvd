<script setup lang="ts">
import { HandCoins } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { coverFrame } from '@/lib/coverFrame'
import CoverImage from '@/components/app/CoverImage.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import type { Item } from '@/api/types'
import { useFieldLabel, useFieldValue, type ItemFieldKey } from '@/lib/itemFields'
import type { GridSize } from '@/stores/ui'

/** One copy in the list layout: the title, below it the platform and the view's fields. L
 * names the fields where there is room. */
const props = defineProps<{
  item: Item
  fields: ItemFieldKey[]
  size: GridSize
  selected?: boolean
}>()
const emit = defineEmits<{ open: [] }>()
const { t } = useI18n()
const value = useFieldValue()
const label = useFieldLabel()

const shown = computed(() =>
  props.fields
    .filter((key) => key !== 'platform.name')
    .map((key) => ({ key, text: value(key, props.item) }))
    .filter(({ text }) => text),
)
const meta = computed(() => shown.value.map(({ text }) => text).join(' · '))
const lent = computed(() => {
  const loan = props.item.active_loan
  if (!loan) return ''
  return loan.borrower ? t('explorer.lentTo', { name: loan.borrower.name }) : t('items.lent')
})
/** A square the cover is fitted into; without one, upright like most covers are. */
const coverBox = computed(() => {
  const side = { s: 36, m: 60, l: 88 }[props.size]
  if (props.item.cover_url) return { width: `${side}px` }
  return { width: `${(side * 5) / 7}px`, marginInline: `${side / 7}px`, aspectRatio: '5 / 7' }
})
</script>

<template>
  <button
    type="button"
    data-testid="item-row"
    :data-item-id="item.id"
    :class="selected && 'bg-accent'"
    class="flex w-full min-w-0 items-center gap-3 px-4 py-2 text-left hover:bg-accent/50 focus-visible:bg-accent/50 focus-visible:outline-none"
    @click="emit('open')"
  >
    <CoverImage
      fit="box"
      :src="item.cover_url"
      :frame="coverFrame(item.release)"
      :aspect="item.cover_aspect"
      :title="item.title"
      :manufacturer="item.release.platform.manufacturer"
      class="shrink-0 rounded-sm bg-transparent"
      :style="coverBox"
    />
    <span class="grid min-w-0 flex-1" :class="size === 's' ? 'gap-1' : 'gap-2'">
      <span
        :class="
          {
            s: 'truncate text-sm font-medium',
            m: 'line-clamp-2 text-base leading-snug font-semibold',
            l: 'line-clamp-2 text-lg leading-snug font-semibold tracking-tight',
          }[size]
        "
      >
        {{ item.title }}
      </span>
      <span class="flex min-w-0 items-center gap-2">
        <PlatformBadge :platform="item.release.platform" class="shrink-0" />
        <span
          v-if="lent && size !== 's'"
          class="inline-flex shrink-0 items-center gap-1 rounded-sm bg-warning px-1.5 py-0.5 text-[10px] font-semibold text-black/80"
        >
          <HandCoins class="size-3 shrink-0" /> <span class="max-w-32 truncate">{{ lent }}</span>
        </span>
        <span v-if="size !== 'l'" class="truncate text-xs text-muted-foreground">{{ meta }}</span>
      </span>
      <template v-if="size === 'l' && meta">
        <span class="truncate text-xs text-muted-foreground sm:hidden">{{ meta }}</span>
        <span class="hidden min-w-0 gap-5 sm:flex" data-testid="row-fields">
          <span v-for="field in shown" :key="field.key" class="min-w-0 text-xs">
            <span
              class="block truncate font-mono text-[10px] tracking-wider text-muted-foreground uppercase"
              >{{ label(field.key) }}</span
            >
            <span class="block truncate">{{ field.text }}</span>
          </span>
        </span>
      </template>
    </span>
    <HandCoins
      v-if="lent && size === 's'"
      class="size-4 shrink-0 text-warning"
      :aria-label="lent"
    />
  </button>
</template>
