import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  useUiStore,
  type BrowseLayout,
  type BrowseSettings,
  type GridSize,
  type Layout,
  type ListColumns,
} from '@/stores/ui'
import {
  groupEntries,
  sortEntries,
  type Group,
  type LocalSource,
  type Section,
  type SectionKey,
  type Sort,
} from './source'
import { foldable, treeOf } from './tree'
import { useCollapsed } from './useCollapsed'

interface Options<T, K extends string, L extends BrowseLayout> {
  source: LocalSource<T, K>
  entries: MaybeRefOrGetter<readonly T[] | undefined>
  /** Names the list: what it remembers and what is folded in goes by it. */
  list: MaybeRefOrGetter<string>
  /** What it's split by unless one picks something else. */
  section?: MaybeRefOrGetter<SectionKey<NoInfer<K>>>
  /** What it's sorted by and how it's shown until one picks something else; by title and
   * as a grid if the page doesn't say. `-key` is descending. */
  sort?: NoInfer<K> | `-${NoInfer<K>}`
  layout?: MaybeRefOrGetter<NoInfer<L>>
  /** How large its pictures are until one picks a size; else m in a grid, s in rows. */
  sizes?: { grid?: GridSize; list?: GridSize }
  /** How many columns its list has until one picks a number; else one. */
  columns?: ListColumns
  /** The ones there are to pick from, if not all. */
  layouts?: readonly L[]
  /** What a search looks through besides the title. */
  words?: (entry: T) => string
}

/**
 * Searching, sorting and splitting up entries that are all in the browser, and how they are
 * shown. What was picked lives in the URL (`find`, `sort`, `s`), so going back and sharing
 * keep it; all but the search is remembered too, for each list by itself (`ui.browse`).
 */
export function useBrowse<T, K extends string, L extends BrowseLayout = Layout>(
  options: Options<T, K, L>,
) {
  const { source, words } = options
  const layouts =
    options.layouts ?? (['grid', 'list', 'table'] as readonly BrowseLayout[] as readonly L[])
  const route = useRoute()
  const router = useRouter()
  const ui = useUiStore()
  const asked = (name: string) => {
    const value = route.query[name]
    return typeof value === 'string' ? value : undefined
  }
  const set = (name: string, value: string | undefined) =>
    void router.replace({ query: { ...route.query, [name]: value } })
  const own = computed(() => ui.browse[toValue(options.list)] ?? {})
  const remember = (picked: BrowseSettings) => {
    ui.browse = { ...ui.browse, [toValue(options.list)]: { ...own.value, ...picked } }
  }
  const layout = computed({
    get: (): L => {
      const picked = layouts.find((one) => one === own.value.layout)
      return picked ?? toValue(options.layout) ?? ('grid' as L)
    },
    set: (value: L) => remember({ layout: value }),
  })
  const isTree = computed(() => layout.value === 'tree')
  const inRows = computed(() => isTree.value || layout.value === 'list')
  /** The pictures' size; grid and list have one each. */
  const size = computed({
    get: () =>
      inRows.value
        ? (own.value.listSize ?? options.sizes?.list ?? 's')
        : (own.value.gridSize ?? options.sizes?.grid ?? 'm'),
    set: (value: GridSize) => remember(inRows.value ? { listSize: value } : { gridSize: value }),
  })
  const columns = computed({
    get: () => own.value.columns ?? options.columns ?? 1,
    set: (value: ListColumns) => remember({ columns: value }),
  })
  const known = (key: string): key is K => key in source.fields()

  const find = computed(() => asked('find') ?? '')
  const written = ({ key, desc }: Sort<K>) => `${desc ? '-' : ''}${key}`
  const read = (raw: string): Sort<K> | undefined => {
    const key = raw.replace(/^-/, '')
    return known(key) ? { key, desc: raw.startsWith('-') } : undefined
  }
  const first = read(options.sort ?? '') ?? { key: source.titleKey, desc: false }
  const sort = computed<Sort<K>>(() => read(asked('sort') ?? own.value.sort ?? '') ?? first)
  function setSort(way: Sort<K>) {
    const picked = written(way) === written(first) ? undefined : written(way)
    remember({ sort: picked })
    set('sort', picked)
  }
  const usual = () => toValue(options.section) ?? ''
  const section = computed<SectionKey<K>>(() => {
    if (isTree.value) return ''
    const raw = asked('s') ?? own.value.section ?? usual()
    return known(raw) && source.fields()[raw].group ? raw : ''
  })
  function setSection(key: SectionKey<K>) {
    // "," = none, where there usually is one.
    const picked = key === usual() ? undefined : key || ','
    remember({ section: picked })
    set('s', picked)
  }
  /** A column's heading: ascending, descending, then as usual again. */
  function sortBy(key: K) {
    if (sort.value.key !== key) setSort({ key, desc: false })
    else if (key === first.key || !sort.value.desc) setSort({ key, desc: !sort.value.desc })
    else setSort(first)
  }

  /** As the page has it by itself. */
  const usually = computed((): BrowseSettings => ({
    layout: toValue(options.layout) ?? 'grid',
    gridSize: options.sizes?.grid ?? 'm',
    listSize: options.sizes?.list ?? 's',
    columns: options.columns ?? 1,
    sort: written(first),
    section: usual() || ',',
  }))
  const isUsual = computed(() => {
    const picked = { ...usually.value, ...own.value }
    picked.sort = written(sort.value)
    picked.section = asked('s') ?? own.value.section ?? usually.value.section
    return Object.entries(usually.value).every(
      ([key, value]) => (picked[key as keyof BrowseSettings] ?? value) === value,
    )
  })
  /** Everything as the page has it by itself; a search stays. */
  function reset() {
    const { [toValue(options.list)]: _, ...others } = ui.browse
    ui.browse = others
    void router.replace({ query: { ...route.query, sort: undefined, s: undefined } })
  }

  const found = computed(() => {
    const parts = find.value.toLowerCase().split(/\s+/).filter(Boolean)
    const entries = toValue(options.entries) ?? []
    const matching = entries.filter((entry) => {
      const text = `${source.title(entry)} ${words?.(entry) ?? ''}`.toLowerCase()
      return parts.every((part) => text.includes(part))
    })
    return sortEntries(source, matching, sort.value)
  })
  const sections = computed(() =>
    section.value ? groupEntries(source, found.value, section.value) : [],
  )
  const folded = useCollapsed(
    // What a search finds in a tree is in sight, whatever was folded in before.
    () => `${toValue(options.list)}|${isTree.value ? `tree|${find.value}` : section.value}`,
    () => {
      if (isTree.value) return foldable(tree.value, source.id)
      // All at once: the outer ones, so opening one shows what is in it.
      const [only, ...others] = sections.value
      return (only && !others.length ? only.sections : sections.value).map(({ key }) => key)
    },
  )
  /** The entries inside one another, if that's how they are shown. */
  const tree = computed(() =>
    isTree.value
      ? treeOf(source, toValue(options.entries) ?? [], found.value, sort.value, folded.isOpen)
      : [],
  )
  const shown = ({ key, label, entries, sections: inner }: Section<T>): Group<T> => ({
    key,
    heading: { label, count: entries.length },
    groups: inner.length ? inner.map(shown) : undefined,
    entries,
    open: folded.isOpen(key),
  })
  const groups = computed<Group<T>[]>(() =>
    section.value ? sections.value.map(shown) : [{ key: '', entries: found.value, open: true }],
  )
  return {
    find,
    setFind: (text: string) => set('find', text || undefined),
    sort,
    setSort,
    sortBy,
    section,
    setSection,
    layout,
    layouts,
    size,
    columns,
    isUsual,
    reset,
    groups,
    tree,
    count: computed(() => found.value.length),
    allCollapsed: folded.all,
    toggle: folded.toggle,
    toggleAll: folded.toggleAll,
  }
}
