import { toValue, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'
import { localSource } from '@/components/browse/source'
import { platformPage } from '@/lib/terms'
import type { PlatformListEntry } from './usePlatforms'

/** "2017", "2001–2007". */
const years = (p: PlatformListEntry) =>
  p.discontinued ? `${p.release_year ?? '?'}–${p.discontinued}` : String(p.release_year ?? '')

/** Platforms for the collection, with the catalog's games or – `inLibrary` – its copies. */
export function usePlatformSource(inLibrary: MaybeRefOrGetter<boolean>) {
  const { t } = useI18n()
  return localSource(
    {
      id: (p: PlatformListEntry) => p.id,
      title: (p) => p.name,
      titleKey: 'name',
      to: (p) => platformPage(p.id),
    },
    () => ({
      name: { label: t('platforms.columns.name'), text: (p) => p.name },
      maker: {
        label: t('platforms.edit.manufacturer'),
        text: (p) => p.manufacturer,
        group: (p) => ({
          key: p.manufacturer,
          label: p.manufacturer || t('platforms.noManufacturer'),
        }),
      },
      kind: {
        label: t('platforms.edit.mediaType'),
        text: (p) => t(`choices.media_type.${p.media_type}`),
        group: (p) => ({ key: p.media_type, label: t(`choices.media_type.${p.media_type}`) }),
      },
      generation: {
        label: t('platforms.columns.generation'),
        text: (p) => (p.generation ? t('platforms.generationN', { n: p.generation }) : ''),
        sort: (p) => p.generation,
        group: (p) => ({
          key: String(p.generation ?? ''),
          label: p.generation ? t('platforms.generationN', { n: p.generation }) : t('groups.none'),
          order: p.generation ?? 0,
        }),
        mono: true,
      },
      years: {
        label: t('platforms.columns.years'),
        text: years,
        sort: (p) => p.release_year,
        mono: true,
      },
      games: {
        label: t(toValue(inLibrary) ? 'terms.copies' : 'platforms.columns.games'),
        text: (p) =>
          t(
            toValue(inLibrary) ? 'common.items' : 'platforms.games',
            { n: p.game_count },
            p.game_count,
          ),
        cell: (p) => String(p.game_count),
        sort: (p) => p.game_count,
        mono: true,
        numeric: true,
      },
    }),
  )
}
