import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import type { Overview, OverviewIn } from '@/api/types'
import { keys } from '@/features/library/composables/queryKeys'
import { useUiStore } from '@/stores/ui'

export function useOverviews(libraryId: MaybeRefOrGetter<string>) {
  return useQuery({
    queryKey: computed(() => keys.overviews(toValue(libraryId))),
    queryFn: () =>
      unwrap(
        api.GET('/api/libraries/{library_id}/overviews', {
          params: { path: { library_id: toValue(libraryId) } },
        }),
      ),
    enabled: computed(() => !!toValue(libraryId)),
  })
}

export function useSaveOverview(libraryId: MaybeRefOrGetter<string>) {
  const client = useQueryClient()
  const invalidate = () =>
    client.invalidateQueries({ queryKey: keys.overviews(toValue(libraryId)) })
  const create = useMutation({
    mutationFn: (body: OverviewIn) =>
      unwrap(
        api.POST('/api/libraries/{library_id}/overviews', {
          params: { path: { library_id: toValue(libraryId) } },
          body,
        }),
      ),
    onSuccess: invalidate,
  })
  const update = useMutation({
    mutationFn: ({ id, body }: { id: string; body: Partial<OverviewIn> }) =>
      unwrap(
        api.PATCH('/api/libraries/{library_id}/overviews/{overview_id}', {
          params: { path: { library_id: toValue(libraryId), overview_id: id } },
          body,
        }),
      ),
    onSuccess: invalidate,
  })
  const remove = useMutation({
    mutationFn: (id: string) =>
      unwrap(
        api.DELETE('/api/libraries/{library_id}/overviews/{overview_id}', {
          params: { path: { library_id: toValue(libraryId), overview_id: id } },
        }),
      ),
    onSuccess: invalidate,
  })
  /** A shared view out of one's own sidebar, or back into it. */
  const hide = useMutation({
    mutationFn: ({ id, hidden }: { id: string; hidden: boolean }) =>
      unwrap(
        api.PUT('/api/libraries/{library_id}/overviews/{overview_id}/hidden', {
          params: { path: { library_id: toValue(libraryId), overview_id: id } },
          body: { hidden },
        }),
      ),
    onSuccess: invalidate,
  })
  return { create, update, remove, hide }
}

/** Shares a view with everybody in the library, or ends that, and says what it means. */
export function useShareView(libraryId: MaybeRefOrGetter<string>) {
  const { t } = useI18n()
  const { update } = useSaveOverview(libraryId)
  return async (view: Overview) => {
    const saved = await update.mutateAsync({ id: view.id, body: { shared: !view.shared } })
    if (!saved.shared) toast.success(t('explorer.viewUnshared'))
    else
      toast.success(t('explorer.viewShared'), {
        description: saved.for_viewers ? undefined : t('explorer.notForViewers'),
      })
  }
}

/** What a view says, for making another one like it. */
export function viewContent(view: Overview): Omit<OverviewIn, 'name'> {
  const { group_by, section, filters, match, sort, layout, fields, show_folders } = view
  return { group_by, section, filters, match, sort, layout, fields, show_folders }
}

/** The view a library opens with: a person's own first one, never one shared with them. */
export const firstView = (all: Overview[]) => all.find((o) => o.mine)

/** The view last opened in this library (else one's first): the sidebar marks it. */
export function useLastView(libraryId: MaybeRefOrGetter<string>) {
  const ui = useUiStore()
  const overviews = useOverviews(libraryId)
  return computed(() => {
    const all = overviews.data.value ?? []
    return all.find((o) => o.id === ui.lastView[toValue(libraryId)]) ?? firstView(all)
  })
}
