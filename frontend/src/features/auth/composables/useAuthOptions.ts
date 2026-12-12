import { useQuery } from '@tanstack/vue-query'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'

/** What the server tells the sign-in pages before anybody is signed in. */
export function useAuthOptions() {
  return useQuery({
    queryKey: ['auth-options'],
    queryFn: () => unwrap(api.GET('/api/auth/options')),
    staleTime: Infinity,
    retry: false,
  })
}
