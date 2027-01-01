import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useUiStore } from '@/stores/ui'
import { useLibraries } from './useLibraries'

/** Picked instead of a library: the catalog with all its games, whoever has them. */
const CATALOG = 'catalog'
/** What was last opened in this tab: a library, by its URL (/l/…) or by opening one of its
 * copies, or the catalog. The account keeps it for the next visit. */
const last = ref<string | null>(null)

/** A copy's page makes its library the current one (the copy belongs there). */
export function openLibrary(id: string): void {
  last.value = id
}
export function openCatalog(): void {
  last.value = CATALOG
}

/** The library in the URL, else the last one opened, else the first one. In it every page
 * shows its copies; in the catalog (`id` is empty then) the games. */
export function useCurrentLibrary() {
  const route = useRoute()
  const ui = useUiStore()
  const libraries = useLibraries()
  const inUrl = computed(() => {
    const id = route.params.libraryId
    return typeof id === 'string' ? id : ''
  })
  const wanted = computed(() => last.value ?? ui.library)
  const inCatalog = computed(() => !inUrl.value && wanted.value === CATALOG)
  const id = computed(() => {
    if (inUrl.value) return inUrl.value
    if (inCatalog.value) return ''
    const all = libraries.data.value ?? []
    return all.find((l) => l.id === wanted.value)?.id ?? all[0]?.id ?? ''
  })
  /** Whose entries a page shows: a library's id, '' for the whole catalog – also for who has
   * no library –, undefined while that isn't known yet. */
  const scope = computed(() =>
    id.value || inCatalog.value || !libraries.isPending.value ? id.value : undefined,
  )
  const library = computed(() => libraries.data.value?.find((l) => l.id === id.value))
  watch(
    () => (inCatalog.value ? CATALOG : id.value),
    (value) => {
      if (!value) return
      last.value = value
      ui.library = value
    },
    { immediate: true },
  )
  return { id, library, libraries, inCatalog, scope }
}
