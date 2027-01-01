import { computed, shallowRef, type Ref } from 'vue'
import type { Item, Release, Schemas, Work } from '@/api/types'
import type { FieldLevel } from '@/lib/itemFields'
import { SPECS, type EditorIn, type ItemForm, type ReleaseForm, type WorkForm } from '../fields'
import { NEW_ITEM } from './blankItem'
import { NEW } from './blankRelease'
import type { CoverDrafts } from './useCoverDraft'

interface AnySpec {
  read: (source: unknown) => unknown
  write: (value: unknown) => object
}
const specsOf = (level: FieldLevel) => SPECS[level] as unknown as Record<string, AnySpec>

interface Entry {
  level: FieldLevel
  id: string
  source: Work | Release | Item
}
export interface Change {
  level: FieldLevel
  id: string
  fields: string[]
}

/**
 * What was changed in the editor, per game, release and copy – only that: a field without a
 * change reads what the server has, also after it was fetched again, and saving sends the
 * changes alone. Changing a value back is no change. Covers are kept in `covers`.
 */
export function useDrafts(
  work: Ref<Work | undefined>,
  releases: Ref<Release[]>,
  items: Ref<Item[]>,
  covers: CoverDrafts,
) {
  const edits = shallowRef<Record<string, Record<string, unknown>>>({})
  const entries = computed<Entry[]>(() => [
    ...(work.value ? [{ level: 'work' as const, id: work.value.id, source: work.value }] : []),
    ...releases.value.map((source) => ({ level: 'release' as const, id: source.id, source })),
    ...items.value.map((source) => ({ level: 'item' as const, id: source.id, source })),
  ])

  const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
  /** Keeps what was typed as it is ("Zelda " on the way to "Zelda II"). */
  function set({ level, id, source }: Entry, name: string, value: unknown) {
    const own = { ...edits.value[id] }
    if (same(value, specsOf(level)[name]!.read(source))) delete own[name]
    else own[name] = value
    edits.value = { ...edits.value, [id]: own }
  }
  /** Whether saving it would change something. */
  function differs({ level, id, source }: Entry, name: string) {
    const { read, write } = specsOf(level)[name]!
    return !same(write(edits.value[id]![name]), write(read(source)))
  }

  /** The fields of one entry to bind inputs to. */
  function form(level: FieldLevel, id: string): object {
    const find = () => entries.value.find((e) => e.level === level && e.id === id)
    return new Proxy(
      {},
      {
        get(_, name) {
          const entry = find()
          const field = entry && specsOf(level)[String(name)]
          if (!field) return undefined
          const own = edits.value[id]
          return own && name in own ? own[String(name)] : field.read(entry.source)
        },
        set(_, name, value) {
          const entry = find()
          if (entry) set(entry, String(name), value)
          return true
        },
      },
    )
  }

  const changes = computed<Change[]>(() =>
    entries.value
      .map((entry) => ({
        level: entry.level,
        id: entry.id,
        fields: [
          ...Object.keys(edits.value[entry.id] ?? {}).filter((name) => differs(entry, name)),
          ...(covers.has(entry.id) ? ['cover'] : []),
        ],
      }))
      // A new copy needs nothing entered to be one.
      .filter((change) => change.fields.length || change.id === NEW_ITEM),
  )
  const patch = ({ level, id, fields }: Change) =>
    Object.assign(
      {},
      ...fields.map((f) =>
        f === 'cover' ? { cover: covers.body(id) } : specsOf(level)[f]!.write(edits.value[id]![f]),
      ),
    ) as object
  const of = (level: FieldLevel) => changes.value.filter((c) => c.level === level)
  const body = computed<EditorIn>(() => ({
    work: of('work').map(patch)[0] ?? null,
    releases: of('release')
      .filter((c) => c.id !== NEW)
      .map((c) => ({ ...patch(c), id: c.id })),
    new_releases: of('release')
      .filter((c) => c.id === NEW)
      .map((c) => patch(c) as Schemas['ReleaseNew']),
    items: of('item')
      .filter((c) => c.id !== NEW_ITEM)
      .map((c) => ({ ...patch(c), id: c.id })),
    new_items: items.value
      .filter((item) => item.id === NEW_ITEM)
      .map((item) => ({
        ...of('item')
          .filter((c) => c.id === NEW_ITEM)
          .map(patch)[0],
        library_id: item.library_id,
        release_id: item.release.id,
      })),
  }))

  return {
    changes,
    body,
    changed: (id: string, name?: string) => {
      const change = changes.value.find((c) => c.id === id)
      return !!change && (name === undefined || change.fields.includes(name))
    },
    /** Whether anything was entered, whatever it is worth. */
    touched: (id: string) => covers.has(id) || Object.keys(edits.value[id] ?? {}).length > 0,
    undo(id: string, name: string) {
      if (name === 'cover') return covers.drop(id)
      const entry = entries.value.find((e) => e.id === id)
      if (entry) set(entry, name, specsOf(entry.level)[name]!.read(entry.source))
    },
    /** Enters what another entry holds (unsaved changes included) as this one's. */
    copyFrom(level: FieldLevel, from: string, to: string, except: string[] = []) {
      const [source, target] = [form(level, from), form(level, to)] as Record<string, unknown>[]
      for (const name of Object.keys(specsOf(level)))
        if (!except.includes(name)) target![name] = source![name]
    },
    discard() {
      edits.value = {}
      covers.clear()
    },
    /** The new covers that are files, by the name the changes give them. */
    files: () =>
      changes.value.flatMap(({ id }) => {
        const file = covers.file(id)
        return file ? [{ name: id, file }] : []
      }),
    workForm: (id: string) => form('work', id) as WorkForm,
    releaseForm: (id: string) => form('release', id) as ReleaseForm,
    itemForm: (id: string) => form('item', id) as ItemForm,
  }
}
