import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import { keys } from '@/features/library/composables/queryKeys'

export function useWork(workId: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => keys.work(toValue(workId))),
    // The key's game, not the caller's present one: others may use the same query longer.
    queryFn: ({ queryKey: [, id = ''] }) =>
      unwrap(api.GET('/api/catalog/works/{work_id}', { params: { path: { work_id: id } } })),
    enabled: computed(() => !!toValue(workId)),
  })
}

/** The copies of one game in a library. */
export function useWorkItems(
  libraryId: MaybeRefOrGetter<string>,
  workId: MaybeRefOrGetter<string>,
) {
  return useQuery({
    queryKey: computed(() => [...keys.items(toValue(libraryId)), 'work', toValue(workId)]),
    queryFn: () =>
      unwrap(
        api.GET('/api/libraries/{library_id}/items', {
          params: {
            path: { library_id: toValue(libraryId) },
            query: { work: toValue(workId), limit: 500 },
          },
        }),
      ),
    enabled: computed(() => !!toValue(libraryId) && !!toValue(workId)),
  })
}

/** Tracking entries (own and shared) for this game. */
export function useWorkTrackings(workId: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => [...keys.trackings, 'work', toValue(workId)]),
    queryFn: () =>
      unwrap(api.GET('/api/watchlist', { params: { query: { work: toValue(workId) } } })),
    enabled: computed(() => !!toValue(workId)),
  })
}

/** The game and its releases once more (admins). */
export function useDuplicateWork() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (workId: string) =>
      unwrap(
        api.POST('/api/catalog/works/{work_id}/duplicate', {
          params: { path: { work_id: workId } },
        }),
      ),
    // Overviews count games.
    onSuccess: () => client.invalidateQueries(),
  })
}
