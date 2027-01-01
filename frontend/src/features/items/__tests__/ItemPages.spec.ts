import { describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeItem, makeLibrary, makeRelease, makeWork } from '@/test/fixtures'
import { mockApi, pageText, renderApp, settle } from '@/test/utils'

const release = makeRelease({ id: 'rel-1', work_id: 'work-1' })
const item = makeItem({
  id: 'item-1',
  release,
  title: 'Mein MK8',
  title_override: 'Mein MK8',
  has_cover_override: true,
  purchase_price: '49.90',
  acquired_on: '2020-01-01',
  location: {
    id: 'loc-1',
    name: 'Box',
    path: 'Office › Box',
    trail: [
      { name: 'Office', kind: 'room' },
      { name: 'Box', kind: 'box' },
    ],
  },
  owner: { id: 'p1', name: 'Lena' },
})

function routes(extra: Record<string, unknown> = {}) {
  return {
    ...layoutRoutes(makeLibrary()),
    'GET /api/libraries/lib-1/tree': { total: 0, group_by: [], nodes: [] },
    'GET /api/libraries/lib-1/items/item-1': item,
    'GET /api/items/item-1': item,
    'GET /api/libraries/lib-1/locations': [
      {
        id: 'loc-1',
        parent_id: null,
        name: 'Box',
        kind: 'box',
        notes: '',
        path: 'Office › Box',
        item_count: 1,
      },
    ],
    'GET /api/libraries/lib-1/people': [
      { id: 'p1', name: 'Lena', email: '', notes: '', open_loans: 0 },
    ],
    'GET /api/catalog/works/work-1': {
      id: 'work-1',
      title: 'MK8',
      media_type: 'game',
      based_on: null,
      versions: [],
      parts: [],
      part_of: [],
      summary: '',
      first_release_date: null,
      first_release_precision: 'day',
      genres: [],
      developers: [],
      cover_url: null,
      releases: [],
    },
    'GET /api/libraries/lib-1/items': { count: 0, items: [] },
    'GET /api/watchlist': [],
    ...extra,
  }
}

async function type(selector: string, value: string) {
  const input = document.querySelector(selector) as HTMLInputElement
  input.value = value
  input.dispatchEvent(new Event('input'))
  await settle()
}

async function submit() {
  await settle()
  document.querySelector('form')!.dispatchEvent(new Event('submit'))
  await settle()
}

describe('another release for a copy', () => {
  const german = makeRelease({ id: 'rel-de', work_id: 'work-1', region: 'de' })
  const game = () => makeWork({ id: 'work-1', releases: [release, german] })
  const choose = async (id: string) => {
    await vi.waitFor(() => expect(document.querySelector(`[data-testid="${id}"]`)).not.toBeNull())
    ;(document.querySelector(`[data-testid="${id}"]`) as HTMLInputElement).click()
    await settle()
  }

  const element = (id: string) => document.querySelector<HTMLButtonElement>(`[data-testid="${id}"]`)
  const pages = (extra: Record<string, unknown> = {}) =>
    routes({
      'GET /api/catalog/works/work-1': game(),
      'GET /api/libraries/lib-1/items': { items: [item], count: 1 },
      'GET /api/play': [],
      'GET /api/play/ratings/work-1': { rating: null },
      'GET /api/catalog/platforms': [release.platform],
      ...extra,
    })

  it('moves the copy to another of the game’s releases', async () => {
    const calls = mockApi(
      pages({ 'PATCH /api/libraries/lib-1/items/item-1': { ...item, release: german } }),
    )
    await renderApp('/edit/work-1?item=item-1')
    await choose('move-item')
    await choose('choose-rel-1')
    // Where it is already is no move.
    expect(element('confirm-move')!.disabled).toBe(true)
    await choose('choose-rel-de')
    await choose('confirm-move')
    await vi.waitFor(() => expect(element('move-copy-dialog')).toBeNull())
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({ release_id: 'rel-de' })
  })

  it('begins a new release as the present one and takes the copy along', async () => {
    const calls = mockApi(
      pages({ 'PATCH /api/editor/work-1': { added: ['rel-uk'], added_items: [] } }),
    )
    const { router } = await renderApp('/edit/work-1?item=item-1')
    await choose('move-item')
    await choose('release-missing')
    await vi.waitFor(() => expect(element('moving-hint')).not.toBeNull())
    // As it is, it would be the same release a second time.
    await choose('edit-save')
    expect(calls.some((c) => c.method === 'PATCH')).toBe(false)
    await type('#release-edition', 'Steelbook')
    await choose('edit-save')
    await vi.waitFor(() => expect(router.currentRoute.value.query.item).toBe('item-1'))
    expect(calls.find((c) => c.method === 'PATCH')!.body).toMatchObject({
      new_releases: [
        { platform_id: release.platform.id, edition: 'Steelbook', item_ids: ['item-1'] },
      ],
    })
    expect(router.currentRoute.value.query.move).toBeUndefined()
  })
})

describe('lend page', () => {
  it('lends to a new person', async () => {
    const calls = mockApi(routes({ 'POST /api/libraries/lib-1/loans': { status: 201, body: {} } }))
    const { router } = await renderApp('/items/item-1/lend')
    await vi.waitFor(() => expect(document.querySelector('#l-name')).not.toBeNull())
    await type('#l-name', ' Max ')
    await type('#l-due', '2026-12-24')
    await submit()
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({
      item_id: 'item-1',
      borrower_id: null,
      borrower_name: 'Max',
      due_on: '2026-12-24',
    })
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/items/item-1'))
  })

  it('shows conflicts', async () => {
    mockApi(
      routes({
        'POST /api/libraries/lib-1/loans': { status: 409, body: { detail: 'Already lent.' } },
      }),
    )
    await renderApp('/items/item-1/lend')
    await vi.waitFor(() => expect(document.querySelector('#l-name')).not.toBeNull())
    await submit()
    await vi.waitFor(() => expect(pageText()).toContain('Already lent.'))
  })
})
