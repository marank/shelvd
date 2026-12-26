import { computed, ref, watch } from 'vue'
import { api } from '@/api/client'
import { ApiError, unwrap } from '@/api/errors'
import { forget, stored } from '@/lib/storage'
import type { Draft } from './useAddRound'

const RETRY = 10_000

const isDraft = (value: unknown): value is Draft => {
  const d = value as Partial<Draft> | null
  return !!d && !!d.id && !!d.platform?.id && !!d.source?.kind && !!d.details?.format
}
const isDrafts = (value: unknown): value is Draft[] => Array.isArray(value) && value.every(isDraft)

/** As the server keeps it: why saving failed is said only here. */
const written = (draft: Draft) => JSON.stringify({ ...draft, error: '' })

/** What is known of one library's list on the server. */
class Kept {
  constructor(readonly libraryId: string) {}
  /** Draft id → as the server has it. */
  readonly there = new Map<string, string>()
  readonly onTheWay = new Map<string, string>()
  readonly removed = new Set<string>()
}

/**
 * The games collected, but not saved yet, kept on the server per person and library: the
 * list is there on every device. Changing `drafts` is enough, the rest follows.
 */
export function useKeptDrafts() {
  const drafts = ref<Draft[]>([])
  /** Why the server doesn't have the list as it is here ('' = it does). */
  const problem = ref<unknown>(null)
  const unkept = computed(() => problem.value !== null)
  let kept = new Kept('')
  let oldKey = ''
  let queue = Promise.resolve()
  let retry: ReturnType<typeof setTimeout> | undefined

  function failed(error: unknown) {
    problem.value = error
    // What the server refuses it will refuse again.
    if (error instanceof ApiError && error.status < 500) return
    clearTimeout(retry)
    retry = setTimeout(sync, RETRY)
  }

  function put(list: Kept, id: string, body: string) {
    list.onTheWay.set(id, body)
    queue = queue.then(async () => {
      try {
        await unwrap(
          api.PUT('/api/drafts/{key}', {
            params: { path: { key: id } },
            body: {
              library_id: list.libraryId || null,
              payload: JSON.parse(body) as Record<string, unknown>,
            },
          }),
        )
        list.there.set(id, body)
        problem.value = null
      } catch (e) {
        failed(e)
      }
      if (list.onTheWay.get(id) === body) list.onTheWay.delete(id)
    })
  }

  function drop(list: Kept, id: string) {
    const was = list.there.get(id) ?? ''
    list.there.delete(id)
    list.removed.add(id)
    queue = queue.then(async () => {
      try {
        await unwrap(api.DELETE('/api/drafts/{key}', { params: { path: { key: id } } }))
        list.there.delete(id)
      } catch (e) {
        // Still there: tried again.
        list.there.set(id, was)
        list.removed.delete(id)
        failed(e)
      }
    })
  }

  /** Sends what differs from the server. */
  function sync() {
    const here = new Set<string>()
    for (const draft of drafts.value) {
      here.add(draft.id)
      const body = written(draft)
      const known = kept.onTheWay.get(draft.id) ?? kept.there.get(draft.id)
      if (known !== body) put(kept, draft.id, body)
    }
    for (const id of new Set([...kept.there.keys(), ...kept.onTheWay.keys()]))
      if (!here.has(id) && !kept.removed.has(id)) drop(kept, id)
  }
  watch(drafts, sync, { deep: true })

  /** The server's list with what has changed here since. `before` was there earlier. */
  function merge(list: Kept, before: Set<string>, rows: { key: string; payload: unknown }[]) {
    const mine = new Map(drafts.value.map((d) => [d.id, d]))
    const theirs: Draft[] = []
    for (const { key, payload } of rows) {
      if (!isDraft(payload) || list.removed.has(key)) continue
      const own = mine.get(key)
      mine.delete(key)
      const changed = own && written(own) !== list.there.get(key)
      theirs.push(changed ? own : payload)
      if (!changed) list.there.set(key, written(payload))
    }
    // Not on the server: new here – or removed on another device.
    for (const id of before) if (mine.delete(id)) list.there.delete(id)
    return [...mine.values(), ...theirs]
  }

  /** Takes in what other devices added, changed and removed. */
  async function refresh(): Promise<void> {
    const list = kept
    sync()
    await queue
    const before = new Set(list.there.keys())
    let rows
    try {
      rows = await unwrap(
        api.GET('/api/drafts', { params: { query: { library_id: list.libraryId || undefined } } }),
      )
    } catch (e) {
      if (list === kept) failed(e)
      return
    }
    // Another library was opened meanwhile.
    if (list !== kept) return
    drafts.value = merge(list, before, rows)
    if (!unkept.value) forget(oldKey)
  }

  /** The person's list for a library, as it was left on whichever device. */
  function open(userId: string, libraryId: string): Promise<void> {
    if (libraryId !== kept.libraryId || !oldKey) {
      sync()
      kept = new Kept(libraryId)
      problem.value = null
      // Where the browser had the list until 2026: taken along once.
      oldKey = `shelvd.add-list.v1.${userId}.${libraryId}`
      drafts.value = stored<Draft[]>(oldKey, [], isDrafts)
    }
    return refresh()
  }

  return { drafts, problem, unkept, open, refresh }
}
