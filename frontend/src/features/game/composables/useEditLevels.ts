import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import type { EditLevelStep } from '@/components/app/EditLevelHead.vue'
import { useItemById, useRelease } from '@/features/items/composables/useItem'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { useWork } from '@/features/works/composables/useWork'
import type { FieldLevel } from '@/lib/itemFields'

/**
 * What the head of a game's, release's or copy's edit page says: how far a change reaches
 * and which of the other two levels can be edited from here.
 *
 * The other levels follow from the entry itself (a copy's release, a release's game) and
 * from the page the editor came from (`?back=`: a copy's or a release's page), so a game
 * opened from a copy leads back to that copy and its release. A level shows only for
 * those who may edit it.
 */
export function useEditLevels(level: FieldLevel, id: MaybeRefOrGetter<string>) {
  const { t } = useI18n()
  const route = useRoute()
  const router = useRouter()
  const own = computed(() => toValue(id))

  const back = computed(() => {
    const value = route.query.back
    return typeof value === 'string' && value.startsWith('/') && !value.startsWith('//')
      ? value
      : ''
  })
  const origin = computed(() => (back.value ? router.resolve(back.value) : null))
  const from = (name: string, param: string) =>
    origin.value?.name === name ? String(origin.value.params[param] ?? '') : ''

  const itemId = computed(() => (level === 'item' ? own.value : from('item', 'itemId')))
  const { item: itemQuery, libraryId } = useItemById(itemId)
  const library = useLibrary(libraryId)

  const ownRelease = useRelease(() => (level === 'release' ? own.value : ''))
  const workId = computed(() => {
    if (level === 'work') return own.value
    if (level === 'release') return ownRelease.data.value?.work_id ?? ''
    return itemQuery.data.value?.release.work_id ?? ''
  })
  const work = useWork(workId)

  const release = computed(() => {
    if (level === 'release') return ownRelease.data.value
    if (level === 'item') return itemQuery.data.value?.release
    // A game: the release one came from, else its only one.
    const releases = work.data.value?.releases ?? []
    const wanted = itemQuery.data.value?.release.id ?? from('release', 'releaseId')
    return (
      releases.find((r) => r.id === wanted) ?? (releases.length === 1 ? releases[0] : undefined)
    )
  })
  /** The copy one came from, if it is one of this game or release. */
  const item = computed(() => {
    const value = itemQuery.data.value
    if (!value || level === 'item') return value
    const fits =
      level === 'release' ? value.release.id === own.value : value.release.work_id === own.value
    return fits ? value : undefined
  })

  const steps = computed<EditLevelStep[]>(() => {
    // Catalog pages return to where one came from; a copy's page is that place.
    const query = { back: level === 'item' ? `/items/${own.value}` : back.value || undefined }
    const list: EditLevelStep[] = []
    if (level === 'work') list.push({ level })
    else if (work.data.value?.can_edit)
      list.push({
        level: 'work',
        to: { name: 'work-edit', params: { workId: workId.value }, query },
      })
    if (level === 'release') list.push({ level })
    else if (release.value?.can_edit)
      list.push({
        level: 'release',
        to: { name: 'release-edit', params: { releaseId: release.value.id }, query },
      })
    if (level === 'item') list.push({ level })
    else if (item.value && canEdit(library.data.value?.role))
      list.push({ level: 'item', to: { name: 'item-edit', params: { itemId: item.value.id } } })
    return list
  })

  const reach = computed(() => {
    if (level === 'work') {
      if (!work.data.value) return ''
      const count = work.data.value.releases.length
      return `${t('levels.edit.reach.work', count)} ${t('levels.edit.elsewhere.work')}`
    }
    if (level === 'release') {
      const value = ownRelease.data.value
      if (!value) return ''
      const what = [value.platform.name, t(`choices.region.${value.region}`), value.edition]
      const release = what.filter(Boolean).join(' · ')
      return `${t('levels.edit.reach.release', { release })} ${t('levels.edit.elsewhere.release')}`
    }
    const name = library.data.value?.name
    return name ? t('levels.edit.reach.item', { library: name }) : ''
  })

  return { reach, steps }
}
