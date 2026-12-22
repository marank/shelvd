import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type MaybeRefOrGetter, toValue } from 'vue'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { ChangeSet } from '@/api/types'

const LIST = ['assistant', 'change-sets'] as const

/** The person's proposals: those waiting, then the ones applied last. */
export function useChangeSets() {
  return useQuery({
    queryKey: LIST,
    queryFn: () => unwrap(api.GET('/api/assistant/changes')),
    // They are made elsewhere, by an AI client: look again whenever the page is opened.
    staleTime: 0,
  })
}

/** How many are waiting, for the user menu. */
export function useOpenChanges(enabled: MaybeRefOrGetter<boolean>) {
  return useQuery({
    queryKey: [...LIST, 'count'],
    queryFn: () => unwrap(api.GET('/api/assistant/changes/count')),
    enabled: computed(() => toValue(enabled)),
    // Asked again when the person comes back from the AI client's window.
    staleTime: 0,
    refetchOnWindowFocus: true,
  })
}

/** Changes a model proposed: what they would do right now, applying and discarding them. */
export function useChangeSet(id: MaybeRefOrGetter<string>) {
  const client = useQueryClient()
  const key = computed(() => ['assistant', 'changes', toValue(id)])
  const path = () => ({ path: { change_set_id: toValue(id) } })
  const changes = useQuery({
    queryKey: key,
    queryFn: () => unwrap(api.GET('/api/assistant/changes/{change_set_id}', { params: path() })),
  })
  const relist = () => client.invalidateQueries({ queryKey: LIST })
  const reload = () => Promise.all([client.invalidateQueries({ queryKey: key.value }), relist()])
  const apply = useMutation({
    mutationFn: (body: { version: string; skip: string[]; skip_view?: boolean }) =>
      unwrap(api.POST('/api/assistant/changes/{change_set_id}/apply', { params: path(), body })),
    onSuccess: (applied: ChangeSet) => {
      client.setQueryData(key.value, applied)
      void relist()
      // Any page may show what has just changed.
      return client.invalidateQueries({ predicate: (query) => query.queryKey[0] !== 'assistant' })
    },
    // It may have been refused because something is different by now: show how it is.
    onError: reload,
  })
  const discard = useMutation({
    mutationFn: () =>
      unwrap(api.POST('/api/assistant/changes/{change_set_id}/discard', { params: path() })),
    onSettled: reload,
  })
  return { changes, apply, discard }
}
