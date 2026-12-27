import { describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeLibrary, makeOverview } from '@/test/fixtures'
import { mockApi, pageText, renderApp, settle } from '@/test/utils'

const own = makeOverview({ group_by: [] })
const foreign = makeOverview({
  id: 'o-ben',
  name: 'Unplayed',
  group_by: [],
  filters: ['game.title~A*'],
  mine: false,
  shared: true,
  owner: 'ben',
})

function routes(overviews = [own, foreign], role: 'owner' | 'editor' | 'viewer' = 'owner') {
  return {
    ...layoutRoutes(makeLibrary({ role }), overviews),
    'GET /api/libraries/lib-1/tree': { total: 0, group_by: [], nodes: [] },
    'GET /api/libraries/lib-1/items': { count: 0, items: [] },
    'POST /api/libraries/lib-1/overviews': { status: 201, body: { ...own, id: 'copy' } },
    'PATCH /api/libraries/lib-1/overviews/:id': { ...own, shared: true, for_viewers: false },
    'PUT /api/libraries/lib-1/overviews/:id/hidden': { status: 204 },
  }
}
const q = (id: string) => document.querySelector<HTMLElement>(`[data-testid="${id}"]`)
async function open(menu: string) {
  await vi.waitFor(() => expect(q(menu)).not.toBeNull())
  q(menu)!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
  await settle()
}

describe('shared views', () => {
  it('shares one of one’s own and says who will not see it', async () => {
    const calls = mockApi(routes())
    await renderApp('/l/lib-1')
    await open('view-actions-overview-1')
    q('sidebar-share-view')!.click()
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'PATCH')).toBe(true))
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({ shared: true })
  })

  it('opens somebody else’s without a way to change it, and makes it one’s own', async () => {
    const calls = mockApi(routes([own, foreign], 'viewer'))
    const { router } = await renderApp('/l/lib-1?v=o-ben&g=platform.name')
    await open('view-menu')
    for (const id of ['save-view', 'edit-view', 'share-view', 'delete-view'])
      expect(q(id)).toBeNull()
    q('save-as-new')!.click()
    await vi.waitFor(() => expect(q('view-shared-switch')).toBeNull())
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('overview-new'))
    await settle()
    document.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'POST')).toBe(true))
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({
      name: 'Unplayed',
      group_by: ['platform.name'],
      filters: ['game.title~A*'],
      shared: false,
    })
  })

  it('hides one for oneself, and a library starts with one’s own', async () => {
    const calls = mockApi(routes([foreign, { ...foreign, id: 'o-gone', hidden: true }], 'viewer'))
    await renderApp('/l/lib-1')
    await vi.waitFor(() => expect(q('all-items')).not.toBeNull())
    expect(pageText()).toContain('ben')
    expect(q('view-actions-o-gone')).toBeNull()
    q('toggle-hidden-views')!.click()
    await settle()
    expect(q('view-actions-o-gone')).not.toBeNull()
    await open('view-actions-o-ben')
    expect(q('sidebar-share-view')).toBeNull()
    q('sidebar-hide-view')!.click()
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'PUT')).toBe(true))
    expect(calls.find((c) => c.method === 'PUT')!.body).toEqual({ hidden: true })
  })
})
