import { useI18n } from 'vue-i18n'
import type { CustomList, ListEntry } from '@/api/types'
import { releaseCover, useReleaseFields } from '@/components/browse/releaseFields'
import { localSource } from '@/components/browse/source'

/** The person's lists for the collection. */
export function useListSource() {
  const { t, d } = useI18n()
  return localSource(
    {
      id: (list: CustomList) => list.id,
      title: (list) => list.name,
      titleKey: 'name',
      to: (list) => ({ name: 'list-detail', params: { listId: list.id } }),
    },
    () => ({
      name: { label: t('fields.name'), text: (list) => list.name },
      entries: {
        label: t('lists.games'),
        text: (list) => t('lists.entries', { n: list.entry_count }, list.entry_count),
        cell: (list) => String(list.entry_count),
        sort: (list) => list.entry_count,
        mono: true,
        numeric: true,
      },
      about: { label: t('fields.description'), text: (list) => list.description },
      created: {
        label: t('lists.createdOn'),
        text: (list) => d(new Date(list.created_at), 'short'),
        sort: (list) => list.created_at,
        mono: true,
      },
    }),
  )
}

/** The games on one list, in the order the person gave them (`position`). */
export function useEntrySource() {
  const { t } = useI18n()
  const releaseFields = useReleaseFields()
  return localSource(
    {
      id: (entry: ListEntry) => entry.id,
      title: (entry) => entry.release.title,
      titleKey: 'game.title',
      to: (entry) => ({ name: 'release', params: { releaseId: entry.release.id } }),
      cover: (entry) => releaseCover(entry.release),
    },
    () => ({
      position: {
        label: t('lists.ownOrder'),
        text: () => '',
        sort: (entry: ListEntry) => entry.position,
      },
      ...releaseFields(
        (entry: ListEntry) => entry.release,
        [
          'game.title',
          'platform.name',
          'release.date',
          'release.year',
          'release.region',
          'publisher.name',
          'game.genres',
          'game.series',
        ],
        ['platform.name', 'release.year', 'release.region', 'publisher.name'],
      ),
      note: { label: t('lists.note'), text: (entry: ListEntry) => entry.note },
    }),
  )
}
