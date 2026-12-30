import { describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeLibrary, makeRelease, makeWork } from '@/test/fixtures'
import { mockApi, renderApp, settle } from '@/test/utils'

const release = makeRelease({
  id: 'rel-1',
  work_id: 'work-1',
  title: 'Dave',
  edition: 'Complete Edition',
})
const summary = {
  id: 'work-2',
  title: 'Dave the Diver',
  platforms: ['Switch'],
  releases: 1,
  cover_url: null,
}

function routes(extra: Record<string, unknown> = {}) {
  return {
    ...layoutRoutes(makeLibrary()),
    'GET /api/libraries/lib-1/tree': { total: 0, group_by: [], nodes: [] },
    'GET /api/libraries/lib-1/items': { count: 0, items: [] },
    'GET /api/watchlist': [],
    'GET /api/catalog/works/work-1': makeWork({ id: 'work-1', title: 'Dave: Complete Edition' }),
    'GET /api/catalog/works/work-2': makeWork({ id: 'work-2' }),
    'GET /api/catalog/releases/rel-1': release,
    'GET /api/catalog/works': [summary],
    ...extra,
  }
}

async function type(selector: string, value: string) {
  const input = document.querySelector(selector) as HTMLInputElement
  input.value = value
  input.dispatchEvent(new Event('input'))
  await settle()
}

describe('move release and merge game', () => {
  const get = (id: string) => document.querySelector<HTMLButtonElement>(`[data-testid="${id}"]`)
  const tap = async (id: string) => {
    await vi.waitFor(() => expect(get(id)).not.toBeNull())
    get(id)!.click()
    await settle()
  }
  /** The editor with one of its dialogs open. */
  async function open(
    extra: Record<string, unknown> = {},
    { at = '?release=rel-1', action = 'move-release' } = {},
  ) {
    const calls = mockApi(
      routes({
        'GET /api/catalog/works/work-1': makeWork({
          id: 'work-1',
          title: 'Dave: Complete Edition',
          releases: [release],
        }),
        'GET /api/play': [],
        'GET /api/play/ratings/work-1': { rating: null },
        'GET /api/play/ratings/work-2': { rating: null },
        'GET /api/play/ratings/work-3': { rating: null },
        'GET /api/catalog/platforms': [release.platform],
        ...extra,
      }),
    )
    const { router } = await renderApp(`/edit/work-1${at}`)
    await tap(action)
    await vi.waitFor(() => expect(get(`${action}-dialog`)).not.toBeNull())
    return { calls, router }
  }

  it('moves a release to another game and stays with it', async () => {
    const { calls, router } = await open({
      'POST /api/catalog/releases/rel-1/move': { ...release, work_id: 'work-2' },
    })
    expect(get('confirm-move')!.disabled).toBe(true)
    await type('[data-testid=work-search]', 'dave')
    await tap('work-option')
    expect(calls.find((c) => c.path === '/api/catalog/works')!.query.get('exclude')).toBe('work-1')
    await tap('confirm-move')
    expect(calls.find((c) => c.method === 'POST')!.body).toEqual({ work_id: 'work-2', title: '' })
    await vi.waitFor(() =>
      expect(router.currentRoute.value.fullPath).toBe('/edit/work-2?release=rel-1'),
    )
  })

  it('splits a release off into a game of its own', async () => {
    const { calls, router } = await open({
      'GET /api/catalog/works/work-3': makeWork({ id: 'work-3' }),
      'POST /api/catalog/releases/rel-1/move': { ...release, work_id: 'work-3' },
    })
    await tap('own-game')
    expect(document.querySelector<HTMLInputElement>('#m-title')!.value).toBe(
      'Dave Complete Edition',
    )
    await type('#m-title', 'Dave Remake')
    await tap('confirm-move')
    expect(calls.find((c) => c.method === 'POST')!.body).toEqual({
      work_id: null,
      title: 'Dave Remake',
    })
    await vi.waitFor(() => expect(router.currentRoute.value.params.workId).toBe('work-3'))
  })

  it('shows when nothing matches and when moving fails', async () => {
    await open({
      'GET /api/catalog/works': [],
      'POST /api/catalog/releases/rel-1/move': {
        status: 400,
        body: { detail: 'The release already belongs to this game.' },
      },
    })
    await type('[data-testid=work-search]', 'zzz')
    await vi.waitFor(() => expect(get('no-games')).not.toBeNull())
    await tap('own-game')
    await tap('confirm-move')
    await vi.waitFor(() =>
      expect(get('move-release-dialog')!.textContent).toContain(
        'The release already belongs to this game.',
      ),
    )
  })

  it('merges a game into another', async () => {
    const { calls, router } = await open(
      {
        'POST /api/catalog/works/work-1/merge': makeWork({ id: 'work-2', title: 'Dave the Diver' }),
      },
      { at: '', action: 'merge-work' },
    )
    expect(get('merge-source')!.textContent).toContain('Dave: Complete Edition')
    expect(get('confirm-move')!.disabled).toBe(true)
    // The search starts with the title minus its edition.
    await tap('work-option')
    expect(calls.find((c) => c.path === '/api/catalog/works')!.query.get('q')).toBe('Dave')
    await tap('confirm-move')
    expect(calls.find((c) => c.method === 'POST')!.body).toEqual({ target_id: 'work-2' })
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/edit/work-2'))
  })
})
