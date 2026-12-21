import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'

/** How much you liked a game, 1–10 (yours alone; the game's, whatever edition or platform). */
export function usePlayRating(workId: MaybeRefOrGetter<string>) {
  const client = useQueryClient()
  const key = computed(() => ['play-rating', toValue(workId)])
  const path = () => ({ params: { path: { work_id: toValue(workId) } } })
  const rating = useQuery({
    queryKey: key,
    queryFn: async () => (await unwrap(api.GET('/api/play/ratings/{work_id}', path()))).rating,
    enabled: computed(() => !!toValue(workId)),
  })
  /** A number rates the game, null takes the rating back. */
  const save = useMutation({
    mutationFn: async (value: number | null) => {
      if (value === null) await unwrap(api.DELETE('/api/play/ratings/{work_id}', path()))
      else
        await unwrap(api.PUT('/api/play/ratings/{work_id}', { ...path(), body: { rating: value } }))
      return value
    },
    // Copies show the rating too (lists, groups).
    onSuccess: (value) => {
      client.setQueryData(key.value, value)
      return Promise.all([
        client.invalidateQueries({ queryKey: ['items'] }),
        client.invalidateQueries({ queryKey: ['tree'] }),
      ])
    },
  })
  return { rating, save }
}
