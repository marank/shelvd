import { useQuery } from '@tanstack/vue-query'
import { useI18n } from 'vue-i18n'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { components } from '@/api/schema'
import { localSource } from '@/components/browse/source'
import { initial } from '@/lib/utils'

export type GameEntry = components['schemas']['GameEntryOut']

/** Every game of the catalog (its overview). */
export function useCatalogGames() {
  return useQuery({
    queryKey: ['works', 'overview'],
    queryFn: () => unwrap(api.GET('/api/catalog/games')),
  })
}

/** Leading articles don't count, as in the library (backend: grouping.sort_title). */
const sortTitle = (title: string) =>
  title.trim().replace(/^(the|a|an|der|die|das|ein|eine|le|la|les|el|los|las)\s+/i, '')

/** The catalog's games for the collection. */
export function useGameSource() {
  const { t } = useI18n()
  const names = (pick: (game: GameEntry) => string[]) => (game: GameEntry) => pick(game).join(', ')
  return localSource(
    {
      id: (game: GameEntry) => game.id,
      title: (game) => game.title,
      titleKey: 'title',
      to: (game) => ({ name: 'work', params: { workId: game.id } }),
      cover: (game) => ({
        src: game.cover_url,
        aspect: game.cover_aspect,
        frame: null,
        manufacturer: game.manufacturer,
      }),
    },
    () => ({
      title: {
        label: t('fields.title'),
        text: (game) => game.title,
        sort: (game) => sortTitle(game.sort_title || game.title),
        group: (game) => {
          const letter = initial(sortTitle(game.sort_title || game.title))
          return { key: letter, label: letter }
        },
        groupLabel: t('itemFields.game.letter'),
      },
      year: {
        label: t('terms.sort.year'),
        text: (game) => String(game.year ?? ''),
        sort: (game) => game.year,
        group: (game) => ({
          key: String(game.year ?? ''),
          label: String(game.year ?? t('groups.none')),
          order: game.year ?? 9999,
        }),
        mono: true,
      },
      platforms: {
        label: t('nav.platforms'),
        text: names((game) => game.platforms.map((p) => p.short_name || p.name)),
      },
      developers: {
        label: t('itemFields.game.developers'),
        text: names((game) => game.developers),
      },
      genres: { label: t('nav.genres'), text: names((game) => game.genres) },
      series: { label: t('nav.series'), text: names((game) => game.series) },
    }),
  )
}
