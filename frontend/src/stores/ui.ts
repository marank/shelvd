import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import { persist, stored } from '@/lib/storage'
import { accountSettings } from './accountSettings'
import { useAuthStore } from './auth'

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

/** How the explorer shows the items. */
export type Layout = 'grid' | 'list' | 'table'
/** A list whose entries lie in one another can be a tree too. */
export type BrowseLayout = Layout | 'tree'
export type GridSize = 's' | 'm' | 'l'

const isNumber = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)
const isBoolean = (v: unknown): v is boolean => typeof v === 'boolean'
const isLayout = (v: unknown): v is Layout => v === 'grid' || v === 'list' || v === 'table'
const isGridSize = (v: unknown): v is GridSize => v === 's' || v === 'm' || v === 'l'
// Older browsers kept the library's id bare, not as JSON: then it is just not taken along.
const isText = (v: unknown): v is string => typeof v === 'string'
const isTexts = (v: unknown): v is string[] =>
  Array.isArray(v) && v.every((entry) => typeof entry === 'string')
const isStringMap = (v: unknown): v is Record<string, string> =>
  !!v &&
  typeof v === 'object' &&
  !Array.isArray(v) &&
  Object.values(v).every((x) => typeof x === 'string')

const isBooleanMap = (v: unknown): v is Record<string, boolean> =>
  !!v &&
  typeof v === 'object' &&
  !Array.isArray(v) &&
  Object.values(v).every((x) => typeof x === 'boolean')

export const SIDEBAR_DEFAULT = 256
export const DETAIL_DEFAULT = 480

/** How many columns a list has; auto = as many as there is room for. */
export const LIST_COLUMNS = ['auto', 1, 2, 3, 4, 5] as const
export type ListColumns = (typeof LIST_COLUMNS)[number]
/** Until 2027 it was a switch: several columns or one. */
const isListColumns = (v: unknown): v is ListColumns | boolean =>
  isBoolean(v) || LIST_COLUMNS.some((n) => n === v)
const listColumnsOf = (v: ListColumns | boolean): ListColumns =>
  isBoolean(v) ? (v ? 'auto' : 1) : v

/** What the field for adding games takes. */
export type AddField = 'code' | 'title'
/** How one page shows its list (`useBrowse`); what is missing is as the page has it. */
export interface BrowseSettings {
  layout?: BrowseLayout
  gridSize?: GridSize
  listSize?: GridSize
  columns?: ListColumns
  /** As in the URL: a field, "-" in front for descending. */
  sort?: string
  /** As in the URL: a field, "," for none. */
  section?: string
}
type KeptSettings = Omit<BrowseSettings, 'columns'> & { columns?: ListColumns | boolean }
const isBrowseSettings = (v: unknown): v is KeptSettings => {
  if (!v || typeof v !== 'object' || Array.isArray(v)) return false
  const { layout, gridSize, listSize, columns, sort, section } = v as Record<string, unknown>
  return (
    (layout === undefined || layout === 'tree' || isLayout(layout)) &&
    (columns === undefined || isListColumns(columns)) &&
    [gridSize, listSize].every((size) => size === undefined || isGridSize(size)) &&
    [sort, section].every((key) => key === undefined || isText(key))
  )
}
const isBrowseMap = (v: unknown): v is Record<string, KeptSettings> =>
  !!v && typeof v === 'object' && !Array.isArray(v) && Object.values(v).every(isBrowseSettings)
const browseSettings = (kept: Record<string, KeptSettings>): Record<string, BrowseSettings> =>
  Object.fromEntries(
    Object.entries(kept).map(([list, { columns, ...others }]) => [
      list,
      columns === undefined ? others : { ...others, columns: listColumnsOf(columns) },
    ]),
  )
const isAddField = (v: unknown): v is AddField => v === 'code' || v === 'title'

/** How the app looks and what is open. What fits a device – theme, layouts, sizes, camera –
 * stays in its browser, the other settings are the account's (`accountSettings`). */
export const useUiStore = defineStore('ui', () => {
  const auth = useAuthStore()
  const account = accountSettings(() => auth.user)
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
  const searches = account.setting('searches', () => [], 'shelvd.searches', isTexts)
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
  /** How this device shows the items, whatever the view; null = not chosen yet, as the view
   * has it. */
  const layout = ref(stored<Layout | null>('shelvd.layout', null, isLayout))
  watch(layout, (v) => persist('shelvd.layout', v))
  const gridSize = account.device('grid_size', 'shelvd.grid-size', 'm', isGridSize)
  /** The covers' size in the list layout, apart from the grid's. */
  const listSize = account.device('list_size', 'shelvd.list-size', 's', isGridSize)
  /** How many columns the explorer's list has. */
  const listColumns = ref(listColumnsOf(stored('shelvd.list-columns', 1, isListColumns)))
  watch(listColumns, (v) => persist('shelvd.list-columns', v))
  /** The platform's badge on the covers of the explorer's grid. */
  const coverBadges = account.setting('cover_badges', () => true, null, isBoolean)
  /** How this device shows the other lists, each page (its list's name) for itself. */
  const browse = ref(browseSettings(stored('shelvd.browse', {}, isBrowseMap)))
  watch(browse, (v) => persist('shelvd.browse', v))
  /** The library last opened (`useCurrentLibrary`). */
  const library = account.setting('library', () => '', 'shelvd.library', isText)
  /** The view last opened in each library (library id → view id): game, release and
   * copy pages show its detail fields, the sidebar marks it. */
  const lastView = account.setting('last_view', () => ({}), 'shelvd.last-view', isStringMap)
  /** Folded-in section headings of the item list ("library|field" → group keys). Not kept
   * beyond the tab: games in a section folded in long ago would seem to be gone. */
  const collapsed = ref<Record<string, string[]>>({})
  /** Adding games: whether the camera is on (null: never set, it is on phones) and what is
   * typed. */
  const addCamera = ref(stored<boolean | null>('shelvd.add-camera', null, isBoolean))
  watch(addCamera, (v) => persist('shelvd.add-camera', v))
  const addField = ref(stored<AddField>('shelvd.add-field', 'title', isAddField))
  watch(addField, (v) => persist('shelvd.add-field', v))
  /** Whether the explorer shows the folders of a level or only their heading. */
  const foldersOpen = account.setting('folders_open', () => true, 'shelvd.folders-open', isBoolean)
  /** Sections of the game page opened or closed by hand ("<focus>.<section>" → open);
   * the others follow the page's defaults. */
  const gameSections = account.setting(
    'game_sections',
    () => ({}),
    'shelvd.game-sections',
    isBooleanMap,
  )
  account.follow()
  watch(sidebarWidth, (v) => persist('shelvd.sidebar-width', v))
  watch(detailPane, (v) => persist('shelvd.detail-pane', v))
  watch(detailWidth, (v) => persist('shelvd.detail-width', v))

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
    layout,
    gridSize,
    listSize,
    listColumns,
    browse,
    library,
    lastView,
    collapsed,
    gameSections,
    foldersOpen,
    coverBadges,
    setTheme,
    openAdd,
    apply,
    /** Sends the account's settings now instead of in a moment. */
    saveSettings: () => account.save(),
  }
})
