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
      summary: '',
      first_release_date: null,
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

  it('moves the copy to another of the game’s releases', async () => {
    const calls = mockApi(
      routes({
        'GET /api/catalog/works/work-1': game(),
        'PATCH /api/libraries/lib-1/items/item-1': { ...item, release: german },
      }),
    )
    const { router } = await renderApp('/items/item-1/release')
    await choose('choose-rel-de')
    expect(pageText()).toContain('Copy · Collection')
    await submit()
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('item'))
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({ release_id: 'rel-de' })
    expect(calls.some((c) => c.method === 'POST')).toBe(false)
  })

  it('makes a new release from the present one and moves the copy there', async () => {
    const british = makeRelease({ id: 'rel-uk', work_id: 'work-1', region: 'uk' })
    const calls = mockApi(
      routes({
        'GET /api/catalog/works/work-1': game(),
        'POST /api/catalog/releases': british,
        'PATCH /api/libraries/lib-1/items/item-1': { ...item, release: british },
      }),
    )
    const { router } = await renderApp('/items/item-1/release')
    await choose('choose-new')
    // Filled in from the present release: that one exists, so nothing new would be made.
    expect(document.querySelector('[data-testid="same-release"]')).not.toBeNull()
    const region = document.querySelector('#nr-region') as HTMLSelectElement
    region.value = 'uk'
    region.dispatchEvent(new Event('change'))
    await settle()
    expect(document.querySelector('[data-testid="same-release"]')).toBeNull()
    await submit()
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('item'))
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({
      work_id: 'work-1',
      title: 'Mario Kart 8 Deluxe',
      platform_id: release.platform.id,
      region: 'uk',
    })
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({ release_id: 'rel-uk' })
  })

  it('takes the release that is there instead of a second one, and changes nothing for the same', async () => {
    const calls = mockApi(routes({ 'GET /api/catalog/works/work-1': game() }))
    const { router } = await renderApp('/items/item-1/release')
    await choose('choose-new')
    await submit()
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('item'))
    expect(calls.some((c) => c.method === 'POST' || c.method === 'PATCH')).toBe(false)
  })

  it('is closed for viewers', async () => {
    mockApi({ ...routes(), ...layoutRoutes(makeLibrary({ role: 'viewer' })) })
    await renderApp('/items/item-1/release')
    await vi.waitFor(() =>
      expect(document.querySelector('[data-testid="forbidden"]')).not.toBeNull(),
    )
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
