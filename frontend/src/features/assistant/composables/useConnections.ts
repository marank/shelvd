import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'

const KEY = ['assistant', 'connections']

/** Leaving the app for the client's address; an object, so tests can watch it. */
export const browser = { go: (url: string) => window.location.assign(url) }

/** AI clients you let in by signing in, and the way to put one out again. */
export function useConnections() {
  const client = useQueryClient()
  const connections = useQuery({
    queryKey: KEY,
    queryFn: () => unwrap(api.GET('/api/assistant/connections')),
  })
  const disconnect = useMutation({
    mutationFn: (id: string) =>
      unwrap(
        api.DELETE('/api/assistant/connections/{connection_id}', {
          params: { path: { connection_id: id } },
        }),
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: KEY }),
  })
  return { connections, disconnect }
}

/** A client's request to be let in. `search` is the page's query – the client's OAuth
 * request –, which the server reads as it came: nothing of it is taken apart here. */
export function useConnect(search: string) {
  const asItCame = { querySerializer: () => search.replace(/^\?/, '') }
  const asked = useQuery({
    queryKey: ['assistant', 'connect', search],
    queryFn: () => unwrap(api.GET('/api/assistant/connect', asItCame)),
    retry: false,
    staleTime: Infinity,
  })
  const answer = useMutation({
    mutationFn: (body: { allow: boolean; library_ids: string[] }) =>
      unwrap(api.POST('/api/assistant/connect', { body, ...asItCame })),
  })
  return { asked, answer }
}
