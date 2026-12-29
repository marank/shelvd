<script setup lang="ts">
// The search on a phone: what the field in the topbar finds, as plain rows between that
// field and the keyboard. A row opens the copy; Enter shows the library, filtered. A
// scanned barcode is searched like a typed one, and opens the copy if only one has it.
import { History, Plus } from '@lucide/vue'
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { coverFrame } from '@/lib/coverFrame'
import CoverImage from '@/components/app/CoverImage.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { canEdit } from '@/features/library/composables/useLibraries'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { hideKeyboard } from '@/lib/viewport'
import { useUiStore } from '@/stores/ui'
import { useItems } from '../composables/useItems'

const CameraScanner = defineAsyncComponent(
  () => import('@/features/add/components/CameraScanner.vue'),
)
const { t } = useI18n()
const ui = useUiStore()
const route = useRoute()
const router = useRouter()
const { id: libraryId, library } = useCurrentLibrary()

const text = computed(() => ui.searchQuery.trim())
const found = useItems(
  () => (ui.searchOpen && text.value ? libraryId.value : ''),
  () => ({ q: text.value, filters: [], where: [], match: 'all' as const, sort: 'relevance' }),
)
const first = computed(() => found.data.value?.pages[0])
const rows = computed(() => first.value?.items ?? [])
const count = computed(() => first.value?.count ?? 0)
/** The best matches come first; from here on nothing of the words is in the title, the copy
 * fits by its series, publisher, place … Not said when that goes for all of them. */
const plain = (value: string) =>
  value
    .normalize('NFKD')
    .replace(/[\p{M}'’]/gu, '')
    .toLowerCase()
const others = computed(() => {
  const words = plain(text.value).split(/\s+/)
  return rows.value.findIndex((item) => !words.some((word) => plain(item.title).includes(word)))
})
const page = (itemId: string) => ({ name: 'item', params: { itemId } })
const where = (region: string, edition: string) =>
  [region && t(`choices.region.${region}`), edition].filter(Boolean).join(' · ')

/** The code just scanned: a single copy with it is what the person holds in their hand. */
const scanned = ref('')
function onDetect(code: string) {
  scanned.value = code
  ui.searchScanning = false
  ui.searchQuery = code
}
watch([rows, () => found.isFetching.value], () => {
  if (!scanned.value || scanned.value !== text.value || found.isFetching.value || !first.value)
    return
  scanned.value = ''
  if (rows.value.length === 1) void router.push(page(rows.value[0]!.id))
})

function showAll() {
  ui.rememberSearch(text.value)
  void router.push({
    name: 'explorer',
    params: { libraryId: libraryId.value },
    query: { q: text.value },
  })
  ui.closeSearch()
}
function add() {
  ui.closeSearch()
  if (libraryId.value) ui.openAdd(libraryId.value)
}
// Whatever is opened from here gives the page back (not: its filter being cleared).
watch(
  () => route.path,
  () => ui.closeSearch(),
)
const LABEL = 'font-mono text-[11px] tracking-wider text-muted-foreground uppercase'
</script>

<template>
  <section
    class="motion-safe:animate-in motion-safe:fade-in-0 fixed inset-x-0 top-[calc(var(--vv-top)+3rem)] z-30 flex h-[calc(var(--vv-height)-3rem)] flex-col bg-background after:absolute after:inset-x-0 after:top-full after:h-lvh after:bg-background md:hidden"
    :aria-label="t('actions.search')"
    data-testid="search-panel"
  >
    <div v-if="ui.searchScanning" class="shrink-0 border-b p-3">
      <CameraScanner @detect="onDetect" />
    </div>
    <div class="min-h-0 flex-1 overflow-y-auto" @touchstart.passive="hideKeyboard">
      <template v-if="!text">
        <p v-if="!ui.searches.length" class="p-4 text-sm text-muted-foreground">
          {{ t('explorer.search.hint', { library: library?.name ?? '' }) }}
        </p>
        <template v-else>
          <h2 class="px-4 pt-3 pb-1" :class="LABEL">{{ t('explorer.search.recent') }}</h2>
          <ul>
            <li v-for="entry in ui.searches" :key="entry">
              <button
                type="button"
                class="flex w-full items-center gap-3 px-4 py-2.5 text-left text-sm hover:bg-accent"
                data-testid="search-recent"
                @click="ui.searchQuery = entry"
              >
                <History class="size-4 shrink-0 text-muted-foreground" />
                <span class="truncate">{{ entry }}</span>
              </button>
            </li>
          </ul>
        </template>
      </template>
      <div v-else-if="found.isPending.value" class="flex justify-center p-6">
        <Spinner class="size-5" />
      </div>
      <div v-else-if="!rows.length" class="grid justify-items-start gap-3 p-4">
        <p class="text-sm text-muted-foreground" data-testid="search-none">
          {{ t('explorer.search.none', { library: library?.name ?? '' }) }}
        </p>
        <Button v-if="canEdit(library?.role)" size="sm" variant="outline" @click="add">
          <Plus class="size-4" /> {{ t('actions.addGame') }}
        </Button>
      </div>
      <template v-else>
        <ul class="divide-y">
          <li v-for="(item, index) in rows" :key="item.id">
            <h2
              v-if="index && index === others"
              class="border-b bg-muted/40 px-4 py-1.5"
              :class="LABEL"
              data-testid="search-others"
            >
              {{ t('explorer.search.others') }}
            </h2>
            <RouterLink
              :to="page(item.id)"
              class="flex items-center gap-3 px-4 py-2 hover:bg-accent"
              data-testid="search-row"
              @click="ui.rememberSearch(text)"
            >
              <CoverImage
                fit="box"
                :src="item.cover_url"
                :frame="coverFrame(item.release)"
                :aspect="item.cover_aspect"
                :title="item.title"
                :manufacturer="item.release.platform.manufacturer"
                class="w-9 shrink-0 rounded-sm"
              />
              <div class="grid min-w-0 flex-1 gap-0.5">
                <p class="truncate text-sm font-medium">{{ item.title }}</p>
                <p class="truncate text-xs text-muted-foreground">
                  {{ where(item.release.region, item.release.edition) }}
                </p>
              </div>
              <PlatformBadge :platform="item.release.platform" class="shrink-0" />
            </RouterLink>
          </li>
        </ul>
        <div class="p-3">
          <Button variant="outline" class="w-full" data-testid="search-all" @click="showAll">
            {{ t('explorer.search.all', { n: count }, count) }}
          </Button>
        </div>
      </template>
    </div>
  </section>
</template>
