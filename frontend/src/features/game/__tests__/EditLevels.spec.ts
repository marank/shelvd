import { describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeItem, makeLibrary, makeRelease, makeWork } from '@/test/fixtures'
import { mockApi, renderApp } from '@/test/utils'

const release = makeRelease({ id: 'rel-1', work_id: 'work-1', edition: 'Booster' })
const item = makeItem({ id: 'item-1', release })

function routes(extra: Record<string, unknown> = {}) {
  return {
    ...layoutRoutes(makeLibrary()),
    'GET /api/libraries/lib-1/tree': { total: 0, group_by: [], nodes: [] },
    'GET /api/catalog/works/work-1': makeWork({ releases: [release] }),
    'GET /api/catalog/releases/rel-1': release,
    'GET /api/items/item-1': item,
    'GET /api/libraries/lib-1/items/item-1': item,
    'GET /api/libraries/lib-1/items': { count: 0, items: [] },
    'GET /api/libraries/lib-1/locations': [],
    'GET /api/libraries/lib-1/people': [],
    'GET /api/watchlist': [],
    ...extra,
  }
}

const q = (id: string) => document.querySelector(`[data-testid="${id}"]`)
const href = (id: string) => q(id)?.getAttribute('href') ?? ''

describe('the level head of edit pages', () => {
  it('names the game, its reach and leads to the release and copy one came from', async () => {
    mockApi(routes())
    await renderApp('/works/work-1/edit?back=/items/item-1')
    await vi.waitFor(() => expect(q('edit-level-item')).not.toBeNull())
    expect(q('edit-level')!.textContent).toContain('Game · Catalog')
    expect(q('edit-reach')!.textContent).toContain('the whole game and its release')
    expect(q('edit-reach')!.textContent).toContain('belong to the release')
    expect(href('edit-level-release')).toBe('/releases/rel-1/edit?back=/items/item-1')
    expect(href('edit-level-item')).toBe('/items/item-1/edit')
    expect(q('edit-level-work')).toBeNull()
  })

  it('counts a game’s releases and offers none of several without knowing which', async () => {
    const other = makeRelease({ id: 'rel-2', work_id: 'work-1' })
    mockApi(routes({ 'GET /api/catalog/works/work-1': makeWork({ releases: [release, other] }) }))
    await renderApp('/works/work-1/edit')
    await vi.waitFor(() => expect(q('edit-reach')).not.toBeNull())
    expect(q('edit-reach')!.textContent).toContain('all 2 releases')
    expect(q('edit-level-switch')).toBeNull()
  })

  it('names the release and leads to its game', async () => {
    mockApi(routes())
    await renderApp('/releases/rel-1/edit?back=/releases/rel-1')
    await vi.waitFor(() => expect(q('edit-level-work')).not.toBeNull())
    expect(q('edit-level')!.textContent).toContain('Release · Catalog')
    expect(q('edit-reach')!.textContent).toContain(`${release.platform.name} · `)
    expect(q('edit-reach')!.textContent).toContain(' · Booster)')
    expect(href('edit-level-work')).toBe('/works/work-1/edit?back=/releases/rel-1')
    expect(q('edit-level-item')).toBeNull()
  })

  it('shows a copy’s editor only what they may edit', async () => {
    mockApi(
      routes({
        'GET /api/catalog/works/work-1': makeWork({ releases: [release], can_edit: false }),
        'GET /api/items/item-1': { ...item, release: { ...release, can_edit: false } },
        'GET /api/libraries/lib-1/items/item-1': {
          ...item,
          release: { ...release, can_edit: false },
        },
      }),
    )
    await renderApp('/items/item-1/edit')
    await vi.waitFor(() => expect(q('edit-reach')).not.toBeNull())
    expect(q('edit-level')!.textContent).toContain('Copy · Collection')
    expect(q('edit-reach')!.textContent).toContain('“Meine Spiele”')
    expect(q('edit-level-switch')).toBeNull()
  })

  it('leads from a copy to its release and game for those who may', async () => {
    mockApi(routes())
    await renderApp('/items/item-1/edit')
    await vi.waitFor(() => expect(q('edit-level-work')).not.toBeNull())
    expect(href('edit-level-release')).toBe('/releases/rel-1/edit?back=/items/item-1')
    expect(href('edit-level-work')).toBe('/works/work-1/edit?back=/items/item-1')
  })
})
