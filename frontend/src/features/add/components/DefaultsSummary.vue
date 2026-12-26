<script setup lang="ts">
// What the next games get, in a line: "PS5 · Shelf 2 · Physical".
import { SlidersHorizontal } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import PlatformIcon from '@/components/app/PlatformIcon.vue'
import type { Platform } from '@/api/types'
import { useLocations } from '@/features/library/composables/useReference'
import type { ItemDetails } from '../composables/useItemDetails'

const props = defineProps<{
  libraryId: string
  platform: Platform | null
  details: ItemDetails
  /** Everything goes to the wishlist: there is no copy to describe. */
  upcoming: boolean
}>()
const { t } = useI18n()
const locations = useLocations(() => props.libraryId)
const summary = computed(() => {
  const { platform, details, upcoming } = props
  const place = locations.data.value?.find((l) => l.id === details.location_id)?.name
  return [
    platform ? platform.short_name || platform.name : t('add.platform.allPlatforms'),
    ...(upcoming ? [t('add.settings.track')] : [place, t(`choices.format.${details.format}`)]),
  ]
    .filter(Boolean)
    .join(' · ')
})
</script>

<template>
  <PlatformIcon v-if="platform" :platform="platform" fallback="symbol" class="size-5" />
  <SlidersHorizontal v-else class="size-5 shrink-0 text-muted-foreground" />
  <span class="min-w-0">
    <span class="block font-medium">{{ t('add.settings.title') }}</span>
    <span class="block truncate text-xs text-muted-foreground" data-testid="defaults-summary">{{
      summary
    }}</span>
  </span>
</template>
