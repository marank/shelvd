<script setup lang="ts">
// The platform of the games to come: the library's most frequent ones a tap away, "More"
// unfolds all of them. It stays set while games are added.
import { ChevronDown, LayoutGrid } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import PlatformIcon from '@/components/app/PlatformIcon.vue'
import { platformColor } from '@/lib/labels'
import type { Platform } from '@/api/types'

const props = defineProps<{
  platforms: Platform[]
  frequent: Platform[]
}>()
const model = defineModel<string>({ required: true })
const { t } = useI18n()
const open = ref(false)
const shown = computed(() => {
  const chosen = props.platforms.find((p) => p.id === model.value)
  return !chosen || props.frequent.some((p) => p.id === chosen.id)
    ? props.frequent
    : [chosen, ...props.frequent.slice(0, 2)]
})
const others = computed(() =>
  open.value ? props.platforms.filter((p) => !shown.value.includes(p)) : [],
)

const TILE =
  'flex h-14 min-w-0 flex-col items-center justify-center gap-1 rounded-lg border px-1 text-xs font-medium transition-colors outline-none focus-visible:ring-3 focus-visible:ring-ring/50'
const tile = (on: boolean) => [
  TILE,
  on ? 'border-primary bg-accent' : 'border-input text-muted-foreground hover:bg-muted/50',
]
/** The chosen platform lights up in its own colour. */
function tint(platform: Platform) {
  if (platform.id !== model.value) return undefined
  const color = platformColor(platform)
  return {
    borderColor: color,
    backgroundColor: `color-mix(in oklab, ${color} 16%, transparent)`,
    color: 'var(--foreground)',
  }
}

function pick(id: string) {
  model.value = id
  open.value = false
}
</script>

<template>
  <fieldset class="min-w-0">
    <legend class="mb-1.5 text-sm font-medium">
      {{ t('fields.platform') }}
    </legend>
    <div
      class="grid grid-cols-5 gap-1.5"
      :class="open && 'max-h-60 overflow-y-auto'"
      data-testid="platforms"
    >
      <button type="button" :class="tile(!model)" :aria-pressed="!model" @click="pick('')">
        <LayoutGrid class="size-6" />
        {{ t('add.platform.all') }}
      </button>
      <template v-for="(group, i) in [shown, others]" :key="i">
        <button
          v-for="p in group"
          :key="p.id"
          type="button"
          :class="tile(p.id === model)"
          :style="tint(p)"
          :aria-pressed="p.id === model"
          :title="p.name"
          data-testid="platform"
          @click="pick(p.id)"
        >
          <PlatformIcon :platform="p" fallback="symbol" class="size-6" />
          <span class="max-w-full truncate">{{ p.short_name || p.name }}</span>
        </button>
        <button
          v-if="i === 0"
          type="button"
          :class="tile(false)"
          :aria-expanded="open"
          :title="t('add.platform.more')"
          data-testid="platform-more"
          @click="open = !open"
        >
          <ChevronDown class="size-6 transition-transform" :class="open && 'rotate-180'" />
          {{ t(open ? 'add.platform.less' : 'add.platform.moreShort') }}
        </button>
      </template>
    </div>
  </fieldset>
</template>
