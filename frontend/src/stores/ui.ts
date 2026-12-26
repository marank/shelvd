import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import { persist, stored } from '@/lib/storage'

export type Theme = 'system' | 'light' | 'dark'
/** Whether the add dialog opens with the camera on (on phones it always does). */
export type AddMode = 'scan' | 'search'
export type AddDestination = 'library' | 'track'
const STORAGE_KEY = 'shelvd.theme'

function readTheme(): Theme {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored === 'light' || stored === 'dark' || stored === 'system') return stored
  } catch {
    // storage blocked
  }
  return 'system'
}

function prefersDark(): boolean {
  return typeof window.matchMedia === 'function'
    ? window.matchMedia('(prefers-color-scheme: dark)').matches
    : false
}

export type GridSize = 's' | 'm' | 'l'
/** How the platforms page and the overviews of companies, genres … list them. */
export type PlatformLayout = 'table' | 'tiles'
export type OverviewSort = 'name' | 'uses'

const isNumber = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)
const isBoolean = (v: unknown): v is boolean => typeof v === 'boolean'
const isGridSize = (v: unknown): v is GridSize => v === 's' || v === 'm' || v === 'l'
const isPlatformLayout = (v: unknown): v is PlatformLayout => v === 'table' || v === 'tiles'
const isOverviewSort = (v: unknown): v is OverviewSort => v === 'name' || v === 'uses'
const isTexts = (v: unknown): v is string[] =>
  Array.isArray(v) && v.every((entry) => typeof entry === 'string')
const isStringMap = (v: unknown): v is Record<string, string> =>
  !!v &&
  typeof v === 'object' &&
  !Array.isArray(v) &&
  Object.values(v).every((x) => typeof x === 'string')

const isListMap = (v: unknown): v is Record<string, string[]> =>
  !!v &&
  typeof v === 'object' &&
  !Array.isArray(v) &&
  Object.values(v).every((x) => Array.isArray(x) && x.every((y) => typeof y === 'string'))

const isBooleanMap = (v: unknown): v is Record<string, boolean> =>
  !!v &&
  typeof v === 'object' &&
  !Array.isArray(v) &&
  Object.values(v).every((x) => typeof x === 'boolean')

export const SIDEBAR_DEFAULT = 256
export const DETAIL_DEFAULT = 480

/** Client-only UI state: theme, layout preferences and whether the add dialog is open. */
/** What the field for adding games takes. */
export type AddField = 'code' | 'title'
const isAddField = (v: unknown): v is AddField => v === 'code' || v === 'title'

export const useUiStore = defineStore('ui', () => {
  const theme = ref<Theme>(readTheme())
  const addOpen = ref(false)
  const addLibraryId = ref<string | null>(null)
  const addMode = ref<AddMode>('search')
  /** Where the add dialog puts a game by default; null = by whether it's out yet. */
  const addDestination = ref<AddDestination | null>(null)
  /** The assistant's panel beside the page (a full screen on phones). */
  const assistantOpen = ref(false)
  /** The search of its own on phones: results under the field, above the keyboard. */
  const searchOpen = ref(false)
  /** What that search looks for (the topbar's field writes it, a scan or a recent one too). */
  const searchQuery = ref('')
  const searchScanning = ref(false)
  /** What was searched last, newest first. */
  const searches = ref(stored('shelvd.searches', [] as string[], isTexts))
  watch(searches, (v) => persist('shelvd.searches', v))
  function rememberSearch(text: string): void {
    const value = text.trim()
    if (value) searches.value = [value, ...searches.value.filter((s) => s !== value)].slice(0, 8)
  }
  function closeSearch(): void {
    searchOpen.value = false
    searchScanning.value = false
  }
  const sidebarWidth = ref(stored('shelvd.sidebar-width', SIDEBAR_DEFAULT, isNumber))
  /** Show a game's details in a third column next to the explorer (desktop). */
  const detailPane = ref(stored('shelvd.detail-pane', false, isBoolean))
  const detailWidth = ref(stored('shelvd.detail-width', DETAIL_DEFAULT, isNumber))
  const gridSize = ref<GridSize>(stored('shelvd.grid-size', 'm', isGridSize))
  const platformLayout = ref<PlatformLayout>(
    stored('shelvd.platform-layout', 'table', isPlatformLayout),
  )
  watch(platformLayout, (v) => persist('shelvd.platform-layout', v))
  const termLayout = ref<PlatformLayout>(stored('shelvd.term-layout', 'table', isPlatformLayout))
  watch(termLayout, (v) => persist('shelvd.term-layout', v))
  const termSort = ref<OverviewSort>(stored('shelvd.term-sort', 'name', isOverviewSort))
  watch(termSort, (v) => persist('shelvd.term-sort', v))
  /** The view last opened in each library (library id → view id): game, release and
   * copy pages show its detail fields, the sidebar marks it. */
  const lastView = ref(stored('shelvd.last-view', {}, isStringMap))
  watch(lastView, (v) => persist('shelvd.last-view', v), { deep: true })
  /** Folded-in section headings of the item list ("library|field" → group keys). */
  const collapsed = ref(stored('shelvd.collapsed-sections', {}, isListMap))
  watch(collapsed, (v) => persist('shelvd.collapsed-sections', v), { deep: true })
  /** Adding games: whether the camera is on (null: never set, it is on phones) and what is
   * typed. */
  const addCamera = ref(stored<boolean | null>('shelvd.add-camera', null, isBoolean))
  watch(addCamera, (v) => persist('shelvd.add-camera', v))
  const addField = ref(stored<AddField>('shelvd.add-field', 'title', isAddField))
  watch(addField, (v) => persist('shelvd.add-field', v))
  /** Whether the explorer shows the folders of a level or only their heading. */
  const foldersOpen = ref(stored('shelvd.folders-open', true, isBoolean))
  watch(foldersOpen, (v) => persist('shelvd.folders-open', v))
  /** Sections of the game page opened or closed by hand ("<focus>.<section>" → open);
   * the others follow the page's defaults. */
  const gameSections = ref(stored('shelvd.game-sections', {}, isBooleanMap))
  watch(gameSections, (v) => persist('shelvd.game-sections', v), { deep: true })
  watch(sidebarWidth, (v) => persist('shelvd.sidebar-width', v))
  watch(detailPane, (v) => persist('shelvd.detail-pane', v))
  watch(detailWidth, (v) => persist('shelvd.detail-width', v))
  watch(gridSize, (v) => persist('shelvd.grid-size', v))

  function apply(): void {
    const dark = theme.value === 'dark' || (theme.value === 'system' && prefersDark())
    document.documentElement.classList.toggle('dark', dark)
  }

  function setTheme(value: Theme): void {
    theme.value = value
  }

  function openAdd(
    libraryId: string,
    mode: AddMode = 'search',
    destination: AddDestination | null = null,
  ): void {
    addLibraryId.value = libraryId
    addMode.value = mode
    addDestination.value = destination
    addOpen.value = true
  }

  watch(theme, (value) => {
    try {
      localStorage.setItem(STORAGE_KEY, value)
    } catch {
      // storage blocked: the theme is just not remembered
    }
    apply()
  })

  return {
    theme,
    addOpen,
    addLibraryId,
    addMode,
    addDestination,
    addCamera,
    addField,
    assistantOpen,
    searchOpen,
    searchQuery,
    searchScanning,
    searches,
    rememberSearch,
    closeSearch,
    sidebarWidth,
    detailPane,
    detailWidth,
    gridSize,
    platformLayout,
    termLayout,
    termSort,
    lastView,
    collapsed,
    gameSections,
    foldersOpen,
    setTheme,
    openAdd,
    apply,
  }
})
