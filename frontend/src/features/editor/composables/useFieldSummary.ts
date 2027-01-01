import { useI18n } from 'vue-i18n'
import { useLocations, usePeople, usePlatforms } from '@/features/library/composables/useReference'
import type { PickedTerm } from '@/features/works/composables/useTerms'
import { useChoiceLabel, type FieldLevel } from '@/lib/itemFields'
import { formatReleaseDate } from '@/lib/releaseDate'
import { textFor, type Texts } from '@/lib/texts'
import { labelKey } from '../fields'
import { useEditor } from './useEditor'
import { useOrigin } from './useOrigin'

type Reader = () => string | string[] | undefined
const names = (terms: PickedTerm[]) => terms.map((term) => term.name)

/** What a field holds right now – unsaved changes included – in a few words, for a group
 * that is folded in. "" = nothing. */
export function useFieldSummary() {
  const { t, n, d, locale } = useI18n()
  const editor = useEditor()
  const choice = useChoiceLabel()
  const locations = useLocations(editor.libraryId)
  const people = usePeople(editor.libraryId)
  const platforms = usePlatforms()

  const work = () => editor.workForm(editor.ids.value.work)
  const release = () => editor.releaseForm(editor.ids.value.release)
  const item = () => editor.itemForm(editor.ids.value.item)
  const chosen = (kind: string, value: string | null) => (value ? choice(kind, value) : '')
  const day = (value: string) => (value ? d(new Date(value), 'short') : '')
  const money = (value: string | number) => (value === '' ? '' : n(Number(value), 'currency'))
  /** A bare figure doesn't say what it is. */
  const labelled = (level: FieldLevel, name: string, value: string) =>
    value && `${t(labelKey({ level, name }))}: ${value}`

  const { origin } = useOrigin()
  const text = (texts: Texts) => textFor(texts, locale.value).text
  const described = (form: () => { summaries: Texts; remarks: Texts }) => ({
    summaries: () => text(form().summaries),
    remarks: () => text(form().remarks),
  })

  const rating = () => {
    const value = editor.play.rating.value
    return value === null ? '' : `${t('game.play.rating')}: ${value}/10`
  }
  const played = (platformId: string) => {
    const { status } = editor.play.stateOf(platformId)
    return status === 'unplayed' ? '' : choice('play_status', status)
  }

  const readers: Record<FieldLevel, Record<string, Reader>> = {
    work: {
      title: () => work().title,
      cover: () => origin('work').own,
      cover_release_id: () => '', // the cover says whose it is
      sort_title: () => labelled('work', 'sort_title', work().sort_title),
      variant: () => chosen('variant', work().variant),
      based_on_id: () =>
        labelled(
          'work',
          'based_on_id',
          work()
            .based_on_id.map((w) => w.title)
            .join(', '),
        ),
      part_ids: () =>
        labelled(
          'work',
          'part_ids',
          work()
            .part_ids.map((w) => w.title)
            .join(', '),
        ),
      franchises: () => names(work().franchises),
      series: () => names(work().series),
      developers: () => names(work().developers),
      first_release_date: () =>
        formatReleaseDate(work().first_release_date, locale.value, t('dates.tba')),
      media_type: () => chosen('media_type', work().media_type),
      genres: () => names(work().genres),
      game_modes: () => work().game_modes.map((v) => choice('game_mode', v)),
      perspectives: () => work().perspectives.map((v) => choice('perspective', v)),
      languages: () => Object.keys(work().languages).map((v) => choice('language', v)),
      play_times: () => {
        const { main, extra, complete } = work().play_times
        return [main, extra, complete].filter((v) => v !== '').map((v) => `${n(Number(v))} h`)
      },
      ...described(work),
      rating,
      play_status: () =>
        [...new Map(editor.releases.value.map((r) => [r.platform.id, r.platform])).values()].map(
          (p) => {
            const status = played(p.id)
            return status && `${p.short_name || p.name}: ${status}`
          },
        ),
      videos: () => {
        const count = work().videos.filter((video) => !video.hidden).length
        return labelled('work', 'videos', count ? String(count) : '')
      },
    },
    release: {
      title: () => editor.titleOf('release'),
      cover: () => origin('release').own,
      platform_id: () => {
        const id = release().platform_id
        return (
          platforms.data.value?.find((p) => p.id === id)?.name ??
          editor.release.value?.platform.name
        )
      },
      region: () => chosen('region', release().region),
      edition: () => release().edition,
      date: () => formatReleaseDate(release().date, locale.value, t('dates.tba')),
      publisher: () => names(release().publisher),
      release_developers: () => names(release().release_developers),
      players_offline: () =>
        labelled('release', 'players_offline', String(release().players_offline)),
      players_online: () => labelled('release', 'players_online', String(release().players_online)),
      age_rating: () => release().age_rating,
      product_code: () => release().product_code,
      release_number: () => labelled('release', 'release_number', String(release().release_number)),
      barcodes: () => release().barcodes,
      ...described(release),
    },
    item: {
      title: () => editor.titleOf('item'),
      cover: () => origin('item').own,
      format: () => chosen('format', item().format),
      status: () => chosen('status', item().status),
      condition: () => chosen('condition', item().condition),
      completeness: () => chosen('completeness', item().completeness),
      location_id: () => locations.data.value?.find((l) => l.id === item().location_id)?.path,
      owner_id: () => people.data.value?.find((p) => p.id === item().owner_id)?.name,
      acquired_on: () => day(item().acquired_on),
      purchase_price: () => labelled('item', 'purchase_price', money(item().purchase_price)),
      current_value: () => labelled('item', 'current_value', money(item().current_value)),
      valued_on: () => labelled('item', 'valued_on', day(item().valued_on)),
      sold_on: () => labelled('item', 'sold_on', day(item().sold_on)),
      sold_price: () => labelled('item', 'sold_price', money(item().sold_price)),
      tags: () => item().tags,
      notes: () => item().notes,
      remarks: () => text(item().remarks),
      rating,
      play_status: () => played(editor.item.value?.release.platform.id ?? ''),
    },
  }
  return (level: FieldLevel, fields: string[]) =>
    fields
      .flatMap((name) => readers[level][name]?.() ?? [])
      .filter(Boolean)
      .join(' · ')
}
