import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { AccessTokenIn } from '@/api/types'

const KEY = ['assistant', 'tokens']

/** The token made a moment ago with its secret: shown once on the access page, kept only
 * in memory, gone with a reload. */
export const fresh = ref<{ id: string; secret: string } | null>(null)

/** Your access tokens for AI clients, and whether the MCP endpoint is open at all. */
export function useAccessTokens() {
  const client = useQueryClient()
  const tokens = useQuery({
    queryKey: KEY,
    queryFn: () => unwrap(api.GET('/api/assistant/tokens')),
  })
  const create = useMutation({
    mutationFn: (body: AccessTokenIn) => unwrap(api.POST('/api/assistant/tokens', { body })),
    onSuccess: (created) => {
      fresh.value = { id: created.token.id, secret: created.secret }
      return client.invalidateQueries({ queryKey: KEY })
    },
  })
  const remove = useMutation({
    mutationFn: (id: string) =>
      unwrap(
        api.DELETE('/api/assistant/tokens/{token_id}', { params: { path: { token_id: id } } }),
      ),
    onSuccess: (_done, id) => {
      if (fresh.value?.id === id) fresh.value = null
      return client.invalidateQueries({ queryKey: KEY })
    },
  })
  return { tokens, create, remove }
}
