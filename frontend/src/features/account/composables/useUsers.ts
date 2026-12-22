import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type MaybeRefOrGetter, toValue } from 'vue'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { AccountChange, AccountIn } from '@/api/types'

const LIST = ['users'] as const

/** Every account, for admins. */
export function useUsers() {
  return useQuery({ queryKey: LIST, queryFn: () => unwrap(api.GET('/api/users')) })
}

/** One account and what an admin does with it; without an id, adding one. */
export function useUser(id: MaybeRefOrGetter<string | undefined>) {
  const client = useQueryClient()
  const path = () => ({ path: { user_id: toValue(id)! } })
  const user = useQuery({
    queryKey: computed(() => [...LIST, toValue(id)]),
    queryFn: () => unwrap(api.GET('/api/users/{user_id}', { params: path() })),
    enabled: computed(() => !!toValue(id)),
  })
  const done = () => client.invalidateQueries({ queryKey: LIST })
  const create = useMutation({
    mutationFn: (body: AccountIn) => unwrap(api.POST('/api/users', { body })),
    onSuccess: done,
  })
  const update = useMutation({
    mutationFn: (body: AccountChange) =>
      unwrap(api.PATCH('/api/users/{user_id}', { params: path(), body })),
    onSuccess: done,
  })
  const password = useMutation({
    mutationFn: (value: string) =>
      unwrap(
        api.POST('/api/users/{user_id}/password', { params: path(), body: { password: value } }),
      ),
  })
  return { user, create, update, password }
}
