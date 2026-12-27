import { computed } from 'vue'
import { useRoute } from 'vue-router'
import type { AttachedGame, Platform } from '@/api/types'
import { useItemById, useRelease } from '@/features/items/composables/useItem'
import { useWork } from '@/features/works/composables/useWork'
import { useUiStore } from '@/stores/ui'

/** A game attached to a question: which one, and what the card shows of it. */
export interface Attachment extends AttachedGame {
  title: string
  cover_url: string | null
  cover_aspect: number | null
  platform?: Platform
}

/** The game open beside the assistant: a game's, release's or copy's page, the editor, or
 * the copy in the explorer's detail column. */
export function useOpenGame() {
  const route = useRoute()
  const ui = useUiStore()

  const open = computed<AttachedGame | undefined>(() => {
    if (!ui.assistantOpen) return undefined
    const { workId, releaseId, itemId } = route.params
    const { release, item } = route.query
    const as = (kind: AttachedGame['kind'], id: unknown) =>
      typeof id === 'string' && id ? { kind, id } : undefined
    if (route.name === 'work') return as('work', workId)
    if (route.name === 'release') return as('release', releaseId)
    if (route.name === 'item') return as('item', itemId)
    if (route.name === 'explorer' && ui.detailPane) return as('item', item)
    if (route.name === 'editor')
      return as('item', item) ?? as('release', release) ?? as('work', workId)
    return undefined
  })
  const idOf = (kind: AttachedGame['kind']) =>
    computed(() => (open.value?.kind === kind ? open.value.id : ''))
  const { item } = useItemById(idOf('item'))
  const release = useRelease(idOf('release'))
  const work = useWork(idOf('work'))

  return computed<Attachment | undefined>(() => {
    if (!open.value) return undefined
    if (open.value.kind === 'work') {
      const game = work.data.value
      return game && { ...open.value, ...shown(game) }
    }
    const box = open.value.kind === 'item' ? item.data.value?.release : release.data.value
    return box && { ...open.value, ...shown(box), platform: box.platform }
  })
}

const shown = (of: Pick<Attachment, 'title' | 'cover_url' | 'cover_aspect'>) => ({
  title: of.title,
  cover_url: of.cover_url,
  cover_aspect: of.cover_aspect,
})
