<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import ToneBox from '@/components/app/ToneBox.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import { Button } from '@/components/ui/button'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { useAuthStore } from '@/stores/auth'
import { useUiStore, type Layout } from '@/stores/ui'
import { platformGround } from '@/lib/labels'
import PlatformMark from '../components/PlatformMark.vue'
import { usePlatformList } from '../composables/usePlatforms'
import { usePlatformSource } from '../composables/usePlatformSource'

/** The platforms of the library's copies – or all there are in the catalog –, by
 * manufacturer. */
const { t } = useI18n()
const auth = useAuthStore()
const ui = useUiStore()
const { library, scope } = useCurrentLibrary()
const platforms = usePlatformList(scope)
const source = usePlatformSource(() => !!scope.value)
const browse = useBrowse({
  source,
  entries: () => platforms.data.value,
  list: 'platforms',
  section: 'maker',
  sizes: { grid: 'l' },
  columns: 'auto',
  words: (p) => `${p.short_name} ${p.manufacturer}`,
})
const { groups, count, sort, section, layout, size, columns } = browse
type Key = Parameters<typeof source.label>[0]
const FIELDS: Record<Layout, Key[]> = {
  grid: ['years', 'games'],
  list: ['kind', 'generation', 'years', 'games'],
  table: ['maker', 'generation', 'years', 'games'],
}
/** Without what the sections say already. */
const fields = computed(() => FIELDS[layout.value].filter((key) => key !== section.value))
const status = computed(() => t('platforms.count', { n: count.value }, count.value))
</script>

<template>
  <BrowsePage
    :title="t('platforms.title')"
    :count="platforms.data.value && count"
    :status="status"
    :error="platforms.error.value"
    data-testid="PlatformsView"
  >
    <template #path>{{ library?.name ?? t('nav.catalog') }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <!-- A new one has no copies: a library wouldn't show it. -->
        <Button v-if="auth.isAdmin && scope === ''" as-child size="sm">
          <RouterLink :to="{ name: 'platform-new' }" data-testid="platform-new">
            <Plus /> <span class="max-sm:sr-only">{{ t('platforms.add') }}</span>
          </RouterLink>
        </Button>
      </BrowseControls>
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="fields"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="platforms.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <!-- A photo of the device, else the logo, else its mark. -->
      <template #picture="{ entry, place }">
        <PlatformMark v-if="place === 'row'" :platform="entry" class="size-full" />
        <ToneBox
          v-else
          :tone="entry.photo_url ? entry.photo_tone : entry.image_tone"
          :photo="!!entry.photo_url"
          class="grid grid-cols-1 grid-rows-1 place-items-center rounded-md border"
          :style="platformGround(entry)"
        >
          <img
            v-if="entry.photo_url || entry.image_url"
            :src="(entry.photo_url || entry.image_url)!"
            alt=""
            loading="lazy"
            :class="entry.photo_url ? 'max-h-full max-w-full p-3' : 'max-h-[55%] max-w-[75%]'"
            class="object-contain"
            data-testid="platform-picture"
          />
          <PlatformMark v-else :platform="entry" class="size-16" />
        </ToneBox>
      </template>
      <template #overlay="{ entry }">
        <span v-if="ui.coverBadges" class="absolute bottom-1.5 left-1.5">
          <PlatformBadge :platform="entry" />
        </span>
      </template>
      <template #badge="{ entry }"><PlatformBadge :platform="entry" class="shrink-0" /></template>
      <template #empty>
        <p class="text-sm text-muted-foreground">{{ t('platforms.none') }}</p>
      </template>
    </BrowseCollection>
  </BrowsePage>
</template>
