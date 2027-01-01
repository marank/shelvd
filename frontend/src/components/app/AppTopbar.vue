<script setup lang="ts">
import { onKeyStroke } from '@vueuse/core'
import { Plus, ScanBarcode, Search, WandSparkles, X } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { Button } from '@/components/ui/button'
import { Kbd } from '@/components/ui/kbd'
import { Separator } from '@/components/ui/separator'
import { SidebarTrigger } from '@/components/ui/sidebar'
import { canEdit } from '@/features/library/composables/useLibraries'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { useAssistantAvailable } from '@/features/assistant/composables/useAssistant'
import { hideKeyboard, onPhone } from '@/lib/viewport'
import { useUiStore } from '@/stores/ui'
import { keyboard } from '@/lib/keyboard'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const ui = useUiStore()
const assistant = useAssistantAvailable()
const { id: libraryId, library, inCatalog } = useCurrentLibrary()
/** The wishlist has a button of its own, which adds there. */
const canAdd = computed(
  () => route.name !== 'wishlist' && !!libraryId.value && canEdit(library.value?.role),
)

const input = ref<HTMLInputElement | null>(null)
/** What the page shows is filtered by: a library's copies, or the catalog's games. */
const asked = () => {
  const found = route.name === 'games' ? route.query.find : route.query.q
  return typeof found === 'string' ? found : ''
}
const query = ref(asked())
watch(asked, (value) => (query.value = value))

/** A phone has no room for what can be searched; its own search view says it. */
const phone = onPhone()

let timer: ReturnType<typeof setTimeout> | undefined
watch(query, (value) => {
  clearTimeout(timer)
  if (!ui.searchOpen && value === asked()) return
  // On a phone the search has a view of its own; the page behind it follows on Enter.
  timer = setTimeout(() => (ui.searchOpen ? (ui.searchQuery = value) : search(value)), 250)
})
// A scanned code or an earlier search, picked in that view.
watch(
  () => ui.searchQuery,
  (value) => (query.value = value),
)
function openSearch() {
  if (ui.searchOpen || !libraryId.value || !onPhone()) return
  ui.searchQuery = query.value
  ui.searchOpen = true
}
/** The X takes the search back, also the one the page behind the phone's search shows. */
function clear() {
  query.value = ''
  if (asked()) search('')
  if (ui.searchOpen) input.value?.focus()
}
function cancelSearch() {
  ui.closeSearch()
  hideKeyboard()
}
// Closed, however: the field says again what the page shows.
watch(
  () => ui.searchOpen,
  (open) => open || (query.value = asked()),
)
/** Enter: the library, filtered, as on a desktop. */
function showAll() {
  hideKeyboard()
  if (!ui.searchOpen) return
  clearTimeout(timer)
  ui.rememberSearch(query.value)
  ui.closeSearch()
  search(query.value)
}
function scan() {
  hideKeyboard()
  ui.searchScanning = !ui.searchScanning
}

function search(value: string) {
  if (inCatalog.value) {
    const here = route.name === 'games'
    if (!here && !value) return
    const target = {
      name: 'games',
      query: { ...(here ? route.query : {}), find: value || undefined },
    }
    void (here ? router.replace(target) : router.push(target))
    return
  }
  if (!libraryId.value) return
  const onExplorer = route.name === 'explorer'
  if (!onExplorer && !value) return
  const nextQuery = { ...(onExplorer ? route.query : {}), q: value || undefined }
  const target = { name: 'explorer', params: { libraryId: libraryId.value }, query: nextQuery }
  if (onExplorer) void router.replace(target)
  else void router.push(target)
}

// "/" focuses the search like in most tools; Escape clears it.
onKeyStroke('/', (event) => {
  const target = event.target as HTMLElement | null
  if (target && ['INPUT', 'TEXTAREA'].includes(target.tagName)) return
  event.preventDefault()
  input.value?.focus()
})
</script>

<template>
  <header
    class="sticky top-0 z-20 flex h-12 shrink-0 items-center gap-2 border-b bg-background/85 px-3 backdrop-blur"
  >
    <template v-if="!ui.searchOpen">
      <SidebarTrigger class="-ml-1" />
      <Separator orientation="vertical" class="mr-1 h-5!" />
    </template>
    <!-- No <label> around it: iOS passes a tap on the X on to the field, which opens the search. -->
    <div
      class="relative flex h-8 max-w-xl min-w-0 flex-1 pointer-coarse:h-9 items-center rounded-md border bg-muted/40 pr-1 focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/30"
    >
      <Search class="pointer-events-none absolute left-2.5 size-4 text-muted-foreground" />
      <input
        v-bind="keyboard.search"
        ref="input"
        v-model="query"
        type="search"
        enterkeyhint="search"
        data-testid="global-search"
        :aria-label="t('actions.search')"
        class="h-full min-w-0 flex-1 bg-transparent pl-8 text-sm outline-none placeholder:text-muted-foreground [&::-webkit-search-cancel-button]:hidden"
        :placeholder="
          phone
            ? t('actions.search')
            : t(inCatalog ? 'topbar.searchCatalog' : 'topbar.searchPlaceholder')
        "
        @keydown.esc="query = ''"
        @keydown.enter="showAll"
        @focus="openSearch"
      />
      <button
        v-if="query"
        type="button"
        class="flex items-center justify-center rounded p-1 text-muted-foreground hover:text-foreground pointer-coarse:-mr-1 pointer-coarse:h-full pointer-coarse:w-11 pointer-coarse:shrink-0"
        :aria-label="t('actions.close')"
        data-testid="search-clear"
        @click.stop.prevent="clear"
      >
        <X class="size-3.5" />
      </button>
      <Kbd v-else class="hidden sm:inline-flex">/</Kbd>
    </div>
    <div v-if="ui.searchOpen" class="ml-auto flex items-center gap-1.5">
      <Button
        size="icon-sm"
        variant="outline"
        :aria-label="t('explorer.search.scan')"
        :aria-pressed="ui.searchScanning"
        :class="ui.searchScanning && 'bg-accent'"
        data-testid="search-scan"
        @click="scan"
      >
        <ScanBarcode class="size-4" />
      </Button>
      <Button size="sm" variant="ghost" data-testid="search-cancel" @click="cancelSearch">
        {{ t('actions.cancel') }}
      </Button>
    </div>
    <div v-else class="ml-auto flex items-center gap-1.5">
      <Button
        v-if="assistant && libraryId"
        size="sm"
        variant="outline"
        data-testid="assistant-button"
        :aria-pressed="ui.assistantOpen"
        :class="ui.assistantOpen && 'bg-accent'"
        @click="ui.assistantOpen = !ui.assistantOpen"
      >
        <WandSparkles class="size-4" />
        <span class="hidden sm:inline">{{ t('nav.assistant') }}</span>
        <span class="sr-only sm:hidden">{{ t('nav.assistant') }}</span>
      </Button>
      <Button v-if="canAdd" size="sm" data-testid="add-button" @click="ui.openAdd(libraryId ?? '')">
        <Plus class="size-4" />
        <span class="hidden sm:inline">{{ t('actions.addGame') }}</span>
      </Button>
    </div>
  </header>
</template>
