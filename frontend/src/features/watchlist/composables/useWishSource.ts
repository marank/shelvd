import { useI18n } from 'vue-i18n'
import type { Tracking } from '@/api/types'
import { releaseCover, useReleaseFields } from '@/components/browse/releaseFields'
import { localSource, type GroupValue } from '@/components/browse/source'
import { formatReleaseDate, relativeHint } from '@/lib/releaseDate'
import { formatDay, formatPrice } from '../lib/format'
import { periodOf, STAGES, stageOf } from '../lib/groups'
import { platformsOf } from '../lib/platforms'
import { TRACKING_STATUSES } from './useWatchlist'

/** The wishlist's entries for the collection. */
export function useWishSource() {
  const { t, locale } = useI18n()
  const releaseFields = useReleaseFields()
  const stage = (entry: Tracking): GroupValue => {
    const key = stageOf(entry)
    return { key, label: t(`tracking.stages.${key}`), order: STAGES.indexOf(key) }
  }
  /** What isn't ordered yet is all wanted: in there what is out, then by month what is
   * to come, last what has no date – announced so or merely not known. */
  const schedule = (entry: Tracking): GroupValue => {
    const now = stageOf(entry)
    if (now === 'onTheWay') return stage(entry)
    const within = { key: 'wanted', label: t('tracking.stages.wanted'), order: 1 }
    if (now === 'wanted' && entry.release.release_date)
      return { key: 'out', label: t('tracking.out'), order: '0', within }
    const { key, label } = periodOf(entry, locale.value)
    return { key, label: label || t('tracking.tba'), order: key, within }
  }
  const status = (entry: Tracking) => t(`choices.tracking.${entry.status}`)
  const date = ({ release }: Tracking) => formatReleaseDate(release, locale.value, t('dates.tba'))
  const platforms = (entry: Tracking) => platformsOf(entry).map((p) => p.name)
  const library = (entry: Tracking) => entry.library?.name ?? ''

  return localSource(
    {
      id: (entry: Tracking) => entry.id,
      title: (entry) => entry.release.title,
      titleKey: 'game.title',
      to: (entry) => ({ name: 'tracking-edit', params: { trackingId: entry.id } }),
      cover: (entry) => releaseCover(entry.release),
    },
    () => ({
      ...releaseFields((entry: Tracking) => entry.release, ['game.title']),
      date: {
        label: t('itemFields.release.date'),
        text: (entry: Tracking) => {
          const hint = relativeHint(entry.release, locale.value)
          return hint ? `${date(entry)} (${hint})` : date(entry)
        },
        cell: date,
        sort: (entry: Tracking) => entry.release.sort_date,
        group: schedule,
        groupLabel: t('tracking.fields.schedule'),
        mono: true,
      },
      stage: {
        label: t('tracking.fields.stage'),
        text: (entry: Tracking) => stage(entry).label,
        sort: (entry: Tracking) => STAGES.indexOf(stageOf(entry)),
        group: stage,
      },
      status: {
        label: t('fields.status'),
        text: status,
        sort: (entry: Tracking) => TRACKING_STATUSES.indexOf(entry.status),
        group: (entry: Tracking) => ({
          key: entry.status,
          label: status(entry),
          order: TRACKING_STATUSES.indexOf(entry.status),
        }),
      },
      platforms: {
        label: t('tracking.edit.platforms'),
        text: (entry: Tracking) => platforms(entry).join(', '),
        group: (entry: Tracking) => {
          const names = platforms(entry)
          return names.length > 1
            ? { key: 'several', label: t('tracking.severalPlatforms'), order: '\uffff' }
            : { key: names[0]!, label: names[0]! }
        },
      },
      region: {
        label: t('itemFields.release.region'),
        text: (entry: Tracking) =>
          [...new Set(entry.releases.map((r) => r.region.toUpperCase()))].join(' / '),
        mono: true,
      },
      ...releaseFields((entry: Tracking) => entry.release, ['publisher.name'], ['publisher.name']),
      shop: {
        label: t('tracking.edit.shop'),
        text: (entry: Tracking) => entry.shop,
        group: (entry: Tracking) => ({
          key: entry.shop,
          label: entry.shop || t('groups.none'),
        }),
      },
      price: {
        label: t('tracking.edit.price'),
        text: (entry: Tracking) => formatPrice(entry.price, locale.value),
        sort: (entry: Tracking) => (entry.price ? Number(entry.price) : null),
        mono: true,
        numeric: true,
      },
      ordered: {
        label: t('tracking.edit.orderedOn'),
        text: (entry: Tracking) =>
          entry.ordered_on ? formatDay(entry.ordered_on, locale.value) : '',
        sort: (entry: Tracking) => entry.ordered_on,
        mono: true,
      },
      by: {
        label: t('tracking.fields.by'),
        text: (entry: Tracking) => (entry.is_mine ? '' : t('tracking.by', { user: entry.user })),
        cell: (entry: Tracking) => entry.user,
        sort: (entry: Tracking) => entry.user,
        group: (entry: Tracking) => ({ key: entry.user, label: entry.user }),
      },
      library: {
        label: t('tracking.edit.targetLibrary'),
        text: (entry: Tracking) =>
          entry.library ? t('tracking.for', { library: entry.library.name }) : '',
        cell: library,
        sort: (entry: Tracking) => library(entry) || null,
        group: (entry: Tracking) => ({
          key: entry.library?.id ?? '',
          label: library(entry) || t('tracking.edit.noLibrary'),
        }),
      },
      owned: {
        label: t('tracking.fields.owned'),
        text: (entry: Tracking) =>
          entry.owned_in.length
            ? t('tracking.ownedIn', { library: entry.owned_in.map((l) => l.name).join(', ') })
            : '',
      },
    }),
  )
}
