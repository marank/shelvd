import type { RouteLocationRaw } from 'vue-router'
import type { CoverFrame } from '@/lib/coverFrame'

/**
 * What a `BrowseCollection` needs to know of its entries – copies, platforms, companies … –, so it
 * shows them all alike. A page describes its entries, it never gets a case of its own in the
 * collection; what only it has goes into the slots.
 */
export interface Source<T, K extends string> {
  id: (entry: T) => string
  title: (entry: T) => string
  /** The title's key: the table's first column. */
  titleKey: K
  /** Its page; without one the collection emits `open`. */
  to?: (entry: T) => RouteLocationRaw
  /** Covers keep their own shapes. Without them the slot `picture` fills even tiles. */
  cover?: (entry: T) => Cover
  label: (key: K) => string
  /** A field as it reads on its own ("12 games"), '' if there is nothing to say. */
  text: (key: K, entry: T) => string
  /** Below a column's heading, if that is less ("12"). */
  cell?: (key: K, entry: T) => string
  mono: (key: K) => boolean
  numeric: (key: K) => boolean
}

interface Cover {
  src: string | null
  aspect: number | null
  frame: CoverFrame | null
  manufacturer: string
}

export interface Heading {
  label: string
  count: number
  note?: string
}

/** A stretch of the list; the only one of a list without sections has no heading. */
export interface Group<T> {
  key: string
  heading?: Heading
  /** The sections inside this one, which hold its entries then. There are no more levels. */
  groups?: Group<T>[]
  /** In the order they're shown. */
  entries: T[]
  open: boolean
}

/** An entry of a tree with those that lie in it. */
export interface TreeNode<T> {
  entry: T
  open: boolean
  /** Only there because something in it was found. */
  onTheWay: boolean
  children: TreeNode<T>[]
}

/** The field a list is split by; '' = none. */
export type SectionKey<K extends string> = K | ''

export interface Sort<K extends string> {
  key: K
  desc: boolean
}

export interface GroupValue {
  key: string
  label: string
  /** What the sections are ordered by, if it isn't the label. */
  order?: number | string
  /** The section this one lies in, if any. Their keys all differ. */
  within?: GroupValue
}

export interface Section<T> extends GroupValue {
  /** All of them, those of the sections inside too. */
  entries: T[]
  sections: Section<T>[]
}

/** One field of entries that are all in the browser: sorted and split up there. */
export interface Field<T> {
  label: string
  text: (entry: T) => string
  cell?: (entry: T) => string
  /** What to sort by, if it isn't the text; nothing comes last. */
  sort?: (entry: T) => number | string | null
  /** The section an entry belongs to; without it the field makes none. */
  group?: (entry: T) => GroupValue
  /** What the sections go by, if they are coarser than the field (its initial). */
  groupLabel?: string
  mono?: boolean
  numeric?: boolean
}

export interface LocalSource<T, K extends string> extends Source<T, K> {
  /** The id of the entry it lies in, if they do that: then there can be a tree. */
  parent?: (entry: T) => string | null
  fields: () => Record<K, Field<T>>
}

/** A source from its fields; `fields` is a function because their labels are translated. */
export function localSource<T, K extends string>(
  own: Pick<LocalSource<T, K>, 'id' | 'title' | 'to' | 'cover' | 'parent'> & {
    titleKey: NoInfer<K>
  },
  fields: () => Record<K, Field<T>>,
): LocalSource<T, K> {
  return {
    ...own,
    fields,
    label: (key) => fields()[key].label,
    text: (key, entry) => fields()[key].text(entry),
    cell: (key, entry) => (fields()[key].cell ?? fields()[key].text)(entry),
    mono: (key) => !!fields()[key].mono,
    numeric: (key) => !!fields()[key].numeric,
  }
}

/** Its fields, in the order they were described. */
export const fieldKeys = <T, K extends string>(source: LocalSource<T, K>): K[] =>
  Object.keys(source.fields()) as K[]

const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' })
const compare = (a: number | string, b: number | string) =>
  typeof a === 'number' && typeof b === 'number' ? a - b : collator.compare(String(a), String(b))

/** Sorted by a field, equal ones by title; what has no value comes last either way. */
export function sortEntries<T, K extends string>(
  source: LocalSource<T, K>,
  entries: readonly T[],
  { key, desc }: Sort<K>,
): T[] {
  const { sort, text } = source.fields()[key]
  const value = (entry: T) => (sort ? sort(entry) : text(entry) || null)
  const byTitle = (a: T, b: T) => collator.compare(source.title(a), source.title(b))
  return [...entries].sort((a, b) => {
    const [x, y] = [value(a), value(b)]
    if (x === null || y === null) return x === y ? byTitle(a, b) : x === null ? 1 : -1
    return compare(x, y) * (desc ? -1 : 1) || byTitle(a, b)
  })
}

function addTo<T>(sections: Section<T>[], value: GroupValue, entry: T): Section<T> {
  let section = sections.find(({ key }) => key === value.key)
  if (!section) sections.push((section = { ...value, entries: [], sections: [] }))
  section.entries.push(entry)
  return section
}

/** In order; the one without a value last. */
function putInOrder<T>(sections: Section<T>[]): Section<T>[] {
  for (const section of sections) putInOrder(section.sections)
  return sections.sort((a, b) =>
    !a.key || !b.key
      ? Number(!a.key) - Number(!b.key)
      : compare(a.order ?? a.label, b.order ?? b.label),
  )
}

/** The entries by a field's sections, and those inside them. */
export function groupEntries<T, K extends string>(
  source: LocalSource<T, K>,
  entries: readonly T[],
  key: K,
): Section<T>[] {
  const sections: Section<T>[] = []
  const { group } = source.fields()[key]
  if (!group) return []
  for (const entry of entries) {
    const value = group(entry)
    const outer = value.within && addTo(sections, value.within, entry)
    addTo(outer?.sections ?? sections, value, entry)
  }
  return putInOrder(sections)
}

/** What there is to say about an entry, field by field. */
export const partsOf = <T, K extends string>(
  source: Source<T, K>,
  fields: readonly K[],
  entry: T,
) => fields.map((key) => ({ key, text: source.text(key, entry) })).filter(({ text }) => text)

/** Links where an entry has a page, buttons where the page decides what opening means. */
export const linkTo = <T, K extends string>(source: Source<T, K>, entry: T) =>
  source.to ? { to: source.to(entry) } : { type: 'button' as const }
