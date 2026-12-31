import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import { makeItem, makeWork } from '@/test/fixtures'
import { mockApi, pageText, renderComponent, settle } from '@/test/utils'
import WatchButton from '../components/WatchButton.vue'
import { versionName } from '../lib/platforms'
import TakeOverView from '../views/TakeOverView.vue'
import WatchlistEditView from '../views/WatchlistEditView.vue'
import WishlistView from '../views/WishlistView.vue'
import { $, $$, libraries, openMenu, several, submitForm, tracking, type } from './fixtures'

type Action = { label: string; onClick: () => void }
const toast = vi.hoisted(() => ({
  success: vi.fn<(message: string, options?: { action?: Action }) => void>(),
  error: vi.fn<(message: string) => void>(),
}))
vi.mock('vue-sonner', async (original) => ({ ...(await original<object>()), toast }))

const entry = several()
const [first, second] = entry.releases
const third = { ...second!, id: 'r-3', platform: { ...second!.platform, id: 'p-3', name: 'Third' } }

function routes(extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/libraries': libraries,
    'GET /api/watchlist': [entry],
    'GET /api/watchlist/:id': entry,
    'GET /api/catalog/works/:id': makeWork({ id: 'w-1', releases: [first!, second!, third] }),
    'GET /api/libraries/:id/locations': [],
    'GET /api/libraries/:id/people': [],
    'PATCH /api/watchlist/:id': tracking({ id: 't-2', release: second!, status: 'bought' }),
    ...extra,
  })
}
const patches = (calls: { method: string; path: string; body: unknown }[]) =>
  calls.filter((c) => c.method === 'PATCH').map(({ path, body }) => ({ path, body }))

describe('a wish for several platforms', () => {
  beforeEach(() => vi.clearAllMocks())

  it('is one row that asks which one was bought', async () => {
    const calls = routes()
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(1))
    expect($('[data-testid="item-row"]').textContent).toContain('OC')
    await openMenu($('[data-testid="next-step"]'))
    expect(pageText()).toContain('For which platform?')
    $('[data-testid="next-r-2"]').click()
    await settle()
    // Taking it back is about the entry it became.
    toast.success.mock.calls[0]![1]!.action!.onClick()
    await settle()
    expect(patches(calls)).toEqual([
      { path: '/api/watchlist/t-1', body: { status: 'bought', release_id: 'r-2' } },
      { path: '/api/watchlist/t-2', body: { status: 'watching' } },
    ])
  })

  it('is split up and sorted by what is known of each wish', async () => {
    const wish = (id: string, extra: Parameters<typeof tracking>[0]) => tracking({ id, ...extra })
    routes({
      'GET /api/watchlist': [
        entry,
        wish('cheap', {
          status: 'bought',
          shop: 'Corner Shop',
          price: '9.99',
          ordered_on: '2026-10-05',
          library: { id: 'lib-1', name: 'Games' },
        }),
        wish('dear', {
          status: 'preordered',
          shop: 'Corner Shop',
          price: '59.99',
          ordered_on: '2026-09-01',
          user: 'bob',
          is_mine: false,
        }),
      ],
    })
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(3))
    const sectionsBy = async (key: string) => {
      await openMenu($('[data-testid="section-picker"]'))
      $(`[data-testid="section-${key}"]`).click()
      await settle()
      return $$('[data-testid="section-header"] span:first-of-type').map((h) =>
        h.textContent.trim(),
      )
    }
    const platform = first!.platform.name
    expect(await sectionsBy('platforms')).toEqual([platform, 'Several platforms'])
    expect(await sectionsBy('status')).toEqual(['Wanted', 'Pre-ordered', 'Bought'])
    expect(await sectionsBy('shop')).toEqual(['Corner Shop', 'Not set'])
    expect(await sectionsBy('library')).toEqual(['Games', 'None'])
    expect(await sectionsBy('by')).toEqual(['alice', 'bob'])

    await sectionsBy('none')
    const sortedBy = async (key: string) => {
      await openMenu($('[data-testid="sort-button"]'))
      $(`[data-testid="sort-${key}"]`).click()
      await settle()
      return $$('[data-item-id]').map((row) => row.dataset.itemId)
    }
    // As numbers and days, not as they read; what has none comes last.
    expect(await sortedBy('price')).toEqual(['cheap', 'dear', 't-1'])
    expect(await sortedBy('ordered')).toEqual(['dear', 'cheap', 't-1'])
    expect(await sortedBy('stage')).toEqual(['cheap', 'dear', 't-1'])
    expect(await sortedBy('status')).toEqual(['t-1', 'dear', 'cheap'])
  })

  it('says that removing it is for all platforms', async () => {
    routes()
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(1))
    await openMenu($('[data-testid="entry-menu"]'))
    expect($$('[data-testid="set-bought"]')).toHaveLength(0)
    $('[data-testid="delete"]').click()
    await settle()
    expect(pageText()).toContain('for all platforms')
  })

  it('lets the platforms be picked on its page', async () => {
    const calls = routes()
    await renderComponent(WatchlistEditView, {
      url: '/watchlist/t-1/edit',
    })
    await vi.waitFor(() => expect($$('[data-testid="platforms"] input')).toHaveLength(3))
    $('[data-testid="platform-r-1"]').click()
    await nextTick()
    $('[data-testid="platform-r-3"]').click()
    await nextTick()
    submitForm()
    await settle()
    expect(patches(calls)[0]?.body).toMatchObject({
      status: 'watching',
      release_ids: ['r-2', 'r-3'],
    })
  })

  it('needs at least one platform, and exactly one when it is bought', async () => {
    const calls = routes()
    await renderComponent(WatchlistEditView, {
      url: '/watchlist/t-1/edit',
    })
    await vi.waitFor(() => expect($$('[data-testid="platforms"] input')).toHaveLength(3))
    $('[data-testid="platform-r-1"]').click()
    await nextTick()
    $('[data-testid="platform-r-2"]').click()
    await nextTick()
    submitForm()
    await settle()
    expect(pageText()).toContain('Choose a platform')

    $('[data-testid="status-bought"]').click()
    await nextTick()
    submitForm()
    await settle()
    expect(patches(calls)).toEqual([])
    type('#tracking-release', 'r-1')
    await nextTick()
    submitForm()
    await settle()
    expect(patches(calls)[0]?.body).toMatchObject({ status: 'bought', release_id: 'r-1' })
  })

  it('asks which one arrived', async () => {
    const calls = routes({
      'POST /api/watchlist/:id/take-over': { status: 201, body: makeItem({ id: 'i-1' }) },
    })
    await renderComponent(TakeOverView, {
      url: '/watchlist/t-1/take-over',
    })
    await vi.waitFor(() => expect($$('#take-release option')).toHaveLength(3))
    submitForm()
    await settle()
    expect(calls.some((c) => c.method === 'POST')).toBe(false)
    type('#take-release', 'r-2')
    await nextTick()
    submitForm()
    await settle()
    expect(calls.find((c) => c.method === 'POST')?.body).toMatchObject({ release_id: 'r-2' })
  })

  it('is known on the page of each of its releases', async () => {
    routes()
    await renderComponent(WatchButton, { props: { releaseId: 'r-2' } })
    await vi.waitFor(() => expect($$('[data-testid="track-chip"]')).toHaveLength(1))
  })

  it('tells two versions for one platform apart', () => {
    const special = { ...first!, id: 'r-9', edition: 'Steelbook' }
    expect(versionName(first!, entry.releases, 'Europe')).toBe(first!.platform.name)
    expect(versionName(special, [first!, special], 'Europe')).toBe(
      `${first!.platform.name} · Europe · Steelbook`,
    )
  })
})
