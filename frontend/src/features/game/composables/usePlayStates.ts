import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { PlayStateIn } from '@/api/types'

/** How far you are with a game, per platform (yours alone, in no library), and saying so. */
export function usePlayStates(workId: MaybeRefOrGetter<string>) {
  const client = useQueryClient()
  const key = computed(() => ['play', toValue(workId)])
  const states = useQuery({
    queryKey: key,
    queryFn: () => unwrap(api.GET('/api/play', { params: { query: { work: toValue(workId) } } })),
    enabled: computed(() => !!toValue(workId)),
  })
  const save = useMutation({
    mutationFn: ({ platformId, body }: { platformId: string; body: PlayStateIn }) =>
      unwrap(
        api.PUT('/api/play/{work_id}/{platform_id}', {
          params: { path: { work_id: toValue(workId), platform_id: platformId } },
          body,
        }),
      ),
    // Copies show the status too (lists, groups, the copy's facts).
    onSuccess: () =>
      Promise.all([
        client.invalidateQueries({ queryKey: key.value }),
        client.invalidateQueries({ queryKey: ['items'] }),
        client.invalidateQueries({ queryKey: ['tree'] }),
      ]),
  })
  return { states, save }
}
