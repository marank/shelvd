import { useQuery } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import { keys } from '@/features/library/composables/queryKeys'

/** Who can sign in to a library, its owner too: whom one of its people may be. */
export function useAccounts(
  libraryId: MaybeRefOrGetter<string>,
  enabled: MaybeRefOrGetter<boolean>,
) {
  return useQuery({
    queryKey: computed(() => [...keys.members(toValue(libraryId)), 'accounts']),
    queryFn: () =>
      unwrap(
        api.GET('/api/libraries/{library_id}/accounts', {
          params: { path: { library_id: toValue(libraryId) } },
        }),
      ),
    enabled: computed(() => !!toValue(libraryId) && toValue(enabled)),
  })
}
