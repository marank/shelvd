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
    q('share-view')!.click()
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
    expect(q('share-view')).toBeNull()
    q('hide-view')!.click()
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'PUT')).toBe(true))
    expect(calls.find((c) => c.method === 'PUT')!.body).toEqual({ hidden: true })
  })

  it('offers the same in the sidebar and above the games, renaming included', async () => {
    const calls = mockApi(routes([own, foreign]))
    await renderApp('/l/lib-1')
    const items = () => [...document.querySelectorAll('[role=menuitem]')].map((i) => i.textContent)
    await open('view-actions-overview-1')
    const beside = items()
    document.activeElement!.dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }),
    )
    await settle()
    await open('view-menu')
    expect(items()).toEqual(beside)

    q('rename-view')!.click()
    await vi.waitFor(() => expect(q('rename-view-input')).not.toBeNull())
    const input = q('rename-view-input') as HTMLInputElement
    input.value = 'Backlog'
    input.dispatchEvent(new Event('input'))
    input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'PATCH')).toBe(true))
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({ name: 'Backlog' })
    expect(q('rename-view-input')).toBeNull()
  })

  it('duplicates one’s own from the sidebar', async () => {
    const calls = mockApi(routes([{ ...own, show_folders: false }]))
    const { router } = await renderApp('/l/lib-1')
    await open('view-actions-overview-1')
    q('duplicate-view')!.click()
    await vi.waitFor(() => expect(router.currentRoute.value.query.v).toBe('copy'))
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({
      name: `${own.name} (copy)`,
      show_folders: false,
    })
  })

  it('leaves the folders out above the games where the view says so', async () => {
    const view = makeOverview({ group_by: ['platform.name'] })
    const node = { field: 'platform.name', key: 'sw', label: 'Switch', count: 1, children: [] }
    const tree = { total: 1, group_by: ['platform.name'], nodes: [node] }
    const base = { ...routes([view]), 'GET /api/libraries/lib-1/tree': tree }
    mockApi(base)
    const { router } = await renderApp('/l/lib-1')
    await vi.waitFor(() => expect(q('folders-toggle')).not.toBeNull())

    const calls = mockApi(base)
    await router.push('/l/lib-1/views/overview-1/edit')
    await vi.waitFor(() => expect(q('view-folders-switch')).not.toBeNull())
    q('view-folders-switch')!.click()
    await settle()
    mockApi({
      ...base,
      'GET /api/libraries/lib-1/overviews': [{ ...view, show_folders: false }],
      'PATCH /api/libraries/lib-1/overviews/:id': ({ body }: { body: unknown }) => {
        calls.push({ method: 'SAVED', body } as (typeof calls)[number])
        return { ...view, show_folders: false }
      },
    })
    document.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('explorer'))
    await vi.waitFor(() => expect(q('sidebar-tree')).not.toBeNull())
    await vi.waitFor(() => expect(q('folders-toggle')).toBeNull())
    expect(calls.find((c) => c.method === 'SAVED')!.body).toMatchObject({ show_folders: false })
  })
})
