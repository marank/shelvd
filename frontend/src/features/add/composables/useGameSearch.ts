import { refDebounced } from '@vueuse/core'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Platform } from '@/api/types'
import { useProviders } from '@/features/library/composables/useReference'
import { gamesOf, onPlatform } from '../lib/games'
import { MIN_QUERY, useCatalogSearch, useProviderSearch } from './useAddApi'

/** One search over the catalog and the online sources, answered as games. */
export function useGameSearch(
  query: MaybeRefOrGetter<string>,
  platformId: MaybeRefOrGetter<string>,
  platforms: MaybeRefOrGetter<Platform[]>,
) {
  const { t } = useI18n()
  const text = computed(() => toValue(query).trim())
  const debounced = refDebounced(text, 300)
  const params = computed(() => ({ q: debounced.value, platform: toValue(platformId) }))
  const providers = useProviders()
  const online = computed(() => !!providers.data.value?.some((p) => p.name === 'igdb' && p.enabled))
  const catalog = useCatalogSearch(params)
  const provider = useProviderSearch(params, online)

  const ready = computed(() => debounced.value.length >= MIN_QUERY)
  const games = computed(() =>
    ready.value && text.value.length >= MIN_QUERY
      ? onPlatform(
          gamesOf(
            catalog.data.value ?? [],
            provider.data.value?.candidates ?? [],
            toValue(platforms),
            debounced.value,
          ),
          toValue(platformId),
        )
      : [],
  )
  const searching = computed(
    () =>
      text.value.length >= MIN_QUERY &&
      (debounced.value !== text.value || catalog.isFetching.value || provider.isFetching.value),
  )
  /** Everybody answered for what is in the field. */
  const settled = computed(() => ready.value && text.value === debounced.value && !searching.value)
  const error = computed(() => {
    const failed = catalog.error.value ?? provider.error.value
    if (failed) return failed.message
    const sources = provider.data.value?.errors ?? []
    return sources.length ? t('add.results.unreachable', { sources: sources.join(', ') }) : ''
  })
  /** Only the catalog is searched. */
  const offline = computed(() => providers.isSuccess.value && !online.value)

  return { games, searching, settled, error, offline }
}
