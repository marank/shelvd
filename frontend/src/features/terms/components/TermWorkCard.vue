<script setup lang="ts">
import { computed } from 'vue'
import CoverImage from '@/components/app/CoverImage.vue'
import PlatformBadges from '@/components/app/PlatformBadges.vue'
import { coverFrame } from '@/lib/coverFrame'
import type { TermWork } from '../composables/useTermPages'

/** A game on a term's page, or a library's copy of it: cover (full width, its own height), first platform, title,
 * year. The text block always has the same height, so in a grid aligned to the bottom
 * the covers of a row stand on one line. */
const props = defineProps<{ work: TermWork }>()
const frame = computed(() => {
  const [platform] = props.work.platforms
  return platform ? coverFrame({ ...props.work, platform }) : null
})
const page = computed(() =>
  props.work.item_id
    ? { name: 'item', params: { itemId: props.work.item_id } }
    : { name: 'work', params: { workId: props.work.id } },
)
</script>

<template>
  <RouterLink
    :to="page"
    class="group/card flex min-w-0 flex-col gap-2 rounded-lg p-1.5 transition hover:bg-accent/50 active:scale-[0.98] focus-visible:ring-[3px] focus-visible:ring-ring/40 focus-visible:outline-none"
    data-testid="term-work"
  >
    <CoverImage
      :src="work.cover_url"
      :aspect="work.cover_aspect"
      :frame="frame"
      :title="work.title"
      :manufacturer="work.manufacturer"
      class="w-full shadow-sm transition group-hover/card:-translate-y-0.5 group-hover/card:shadow-md"
    >
      <PlatformBadges :platforms="work.platforms" class="absolute right-1 bottom-1 left-1" />
    </CoverImage>
    <div class="min-w-0 px-0.5">
      <!-- Two lines for every title: the covers of a row stand on one line. -->
      <p class="line-clamp-2 min-h-[2lh] text-[13px] leading-snug font-medium">
        {{ work.title }}
      </p>
      <p class="tabular truncate font-mono text-[11px] text-muted-foreground">
        {{ work.year ?? '—' }}
      </p>
    </div>
  </RouterLink>
</template>
