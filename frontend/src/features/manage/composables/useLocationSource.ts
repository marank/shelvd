import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Location } from '@/api/types'
import { localSource } from '@/components/browse/source'
import { itemsAt, LOCATION_KINDS } from './locationTree'

/** A library's places for the collection: they lie in one another. */
export function useLocationSource(
  libraryId: MaybeRefOrGetter<string>,
  locations: MaybeRefOrGetter<readonly Location[] | undefined>,
) {
  const { t } = useI18n()
  const known = computed(() => new Map((toValue(locations) ?? []).map((l) => [l.id, l])))
  const outer = ({ parent_id }: Location) => (parent_id ? known.value.get(parent_id) : undefined)
  const direct = (location: Location) => location.item_count ?? 0
  /** With what is in the places inside it. */
  const totals = computed(() => {
    const sums = new Map<string, number>()
    for (const location of known.value.values())
      for (let at: Location | undefined = location; at; at = outer(at))
        sums.set(at.id, (sums.get(at.id) ?? 0) + direct(location))
    return sums
  })
  const total = ({ id }: Location) => totals.value.get(id) ?? 0
  const kind = (location: Location) => t(`choices.location_kind.${location.kind}`)
  const within = (location: Location) => {
    const parent = outer(location)
    return parent ? parent.path || parent.name : ''
  }

  return localSource(
    {
      id: (location: Location) => location.id,
      title: (location) => location.name,
      titleKey: 'name',
      to: (location) => itemsAt(toValue(libraryId), location),
      parent: (location) => location.parent_id,
    },
    () => ({
      name: { label: t('fields.name'), text: (location) => location.name },
      within: {
        label: t('fields.parent'),
        text: within,
        group: (location) => {
          const path = within(location)
          return path
            ? { key: location.parent_id!, label: path, order: path }
            : { key: 'top', label: t('manage.locations.top'), order: '' }
        },
      },
      kind: {
        label: t('fields.kind'),
        text: kind,
        sort: (location) => LOCATION_KINDS.indexOf(location.kind),
        group: (location) => ({
          key: location.kind,
          label: kind(location),
          order: LOCATION_KINDS.indexOf(location.kind),
        }),
      },
      count: {
        label: t('manage.locations.direct'),
        text: (location) => t('common.items', direct(location)),
        cell: (location) => String(direct(location)),
        sort: direct,
        mono: true,
        numeric: true,
      },
      total: {
        label: t('manage.locations.total'),
        text: (location) =>
          total(location) === direct(location)
            ? ''
            : t('manage.locations.withInside', { n: total(location) }),
        cell: (location) => String(total(location)),
        sort: total,
        mono: true,
        numeric: true,
      },
    }),
  )
}
