import type { RouteLocationRaw } from 'vue-router'
import type { Item, Release } from '@/api/types'

type Target =
  | { workId: string }
  | { release: Pick<Release, 'id' | 'work_id'> }
  | { item: { id: string; release: Pick<Release, 'work_id'> } & Partial<Item> }

/** The editor (`/edit/<game>`), opened on the game, one of its releases or a copy. `back` is
 * where saving and Back lead; without it, to the page of what was opened. */
export function editorPage(target: Target, back?: string): RouteLocationRaw {
  const workId =
    'workId' in target
      ? target.workId
      : 'release' in target
        ? target.release.work_id
        : target.item.release.work_id
  return {
    name: 'editor',
    params: { workId },
    query: {
      ...('release' in target ? { release: target.release.id } : {}),
      ...('item' in target ? { item: target.item.id } : {}),
      ...(back ? { back } : {}),
    },
  }
}
