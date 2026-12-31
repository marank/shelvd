import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mockApi, pageText, renderComponent, settle } from '@/test/utils'
import { useUiStore } from '@/stores/ui'
import WishlistView from '../views/WishlistView.vue'
import { $, $$, LIB, libraries, openMenu, tracking, type, upcoming } from './fixtures'

const toast = vi.hoisted(() => ({
  success:
    vi.fn<
      (message: string, options?: { action?: { label: string; onClick: () => void } }) => void
    >(),
  error: vi.fn<(message: string) => void>(),
}))
vi.mock('vue-sonner', async (original) => ({ ...(await original<object>()), toast }))

const entries = [
  tracking({
    id: 't-tba',
    release: upcoming({
      id: 'r-tba',
      title: 'Hollow Knight Silksong 2',
      release_date: null,
      release_precision: 'tba',
      sort_date: '9999-12-31',
    }),
  }),
  tracking({
    id: 't-dec',
    status: 'preordered',
    shop: 'Amazon',
    price: '59.99',
    release: upcoming({
      id: 'r-dec',
      title: 'Pokémon Winds',
      release_date: '2026-12-01',
      release_precision: 'month',
      sort_date: '2026-12-01',
    }),
  }),
  tracking({
    id: 't-nov',
    library: { id: 'lib-3', name: 'Shared' },
    release: upcoming({ id: 'r-nov', title: 'Metroid Prime 4', work_id: 'w-mp4' }),
  }),
  tracking({
    id: 't-2027',
    status: 'bought',
    release: upcoming({
      id: 'r-q',
      title: 'Zelda Next',
      release_date: '2027-04-01',
      release_precision: 'quarter',
      sort_date: '2027-06-30',
    }),
  }),
  tracking({
    id: 't-out',
    status: 'bought',
    release: upcoming({
      id: 'r-out',
      title: 'Mario Kart World',
      release_date: '2026-10-01',
      sort_date: '2026-10-01',
      is_released: true,
    }),
  }),
  tracking({
    id: 't-want',
    release: upcoming({
      id: 'r-want',
      title: 'Chrono Trigger',
      release_date: '1995-03-11',
      sort_date: '1995-03-11',
      is_released: true,
    }),
  }),
]
const foreign = tracking({
  id: 't-bob',
  user: 'bob',
  is_mine: false,
  library: { id: LIB, name: 'Games' },
  release: upcoming({ id: 'r-bob', title: 'Kirby Air Riders' }),
})

function routes(extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/libraries': libraries,
    'GET /api/watchlist': (call: { query: URLSearchParams }) =>
      call.query.get('mine') === 'true' ? entries : [...entries, foreign],
    ...extra,
  })
}

const card = (id: string) => $(`[data-item-id="${id}"]`).closest('li')!

describe('WishlistView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date(2026, 10, 1, 12))
  })
  afterEach(() => vi.useRealTimers())

  it('shows what is on its way, wanted and still to come', async () => {
    const calls = routes()
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(6))
    expect(calls.find((c) => c.path === '/api/watchlist')?.query.get('mine')).toBe('true')

    const sections = () =>
      $$('[data-testid="item-section"]').map((section) => [
        section.querySelector('h3 span')!.textContent.trim(),
        [...section.querySelectorAll<HTMLElement>('[data-item-id]')].map((c) => c.dataset.itemId),
      ])
    // What isn't ordered yet is wanted: in there what is out, then the rest by month.
    expect(sections()).toEqual([
      ['On the way', ['t-out', 't-dec', 't-2027']],
      ['Want to have', ['t-want', 't-nov', 't-tba']],
    ])
    const inside = () =>
      $$('[data-section="wanted"] h4').map((h) => h.textContent.replace(/\s+/g, ' ').trim())
    expect(inside()).toEqual(['Already out1', 'November 20261', 'No date yet1'])
    await openMenu($('[data-testid="section-picker"]'))
    $('[data-testid="section-stage"]').click()
    await settle()
    expect(sections()).toEqual([
      ['On the way', ['t-out', 't-dec', 't-2027']],
      ['Want to have', ['t-want']],
      ['Not out yet', ['t-nov', 't-tba']],
    ])

    // Each has its next step.
    const step = (id: string) => card(id).querySelector('[data-testid="next-step"]')?.textContent
    expect(step('t-want')).toContain('Bought')
    expect(step('t-nov')).toContain('Pre-ordered')
    expect(step('t-out')).toBeUndefined()
    expect(card('t-out').querySelector('[data-testid="take-over"]')?.getAttribute('href')).toBe(
      '/watchlist/t-out/take-over',
    )
    expect(card('t-want').querySelector('[data-testid="take-over"]')).toBeNull()
    // Date with relative hint; the whole row opens the entry.
    expect(card('t-nov').textContent).toContain('(in 3 weeks)')
    expect($('[data-item-id="t-nov"]').getAttribute('href')).toBe('/watchlist/t-nov/edit')
    expect(card('t-nov').textContent).toContain('Library: Shared')
    // The menu: "View game" opens the game, which shows the library you're in.
    await openMenu(card('t-nov').querySelector('[data-testid="entry-menu"]')!)
    await settle()
    expect($('[data-testid="work-link"]').getAttribute('href')).toBe('/works/w-mp4')
    expect($('[data-testid="take-over-menu"]').getAttribute('href')).toBe(
      '/watchlist/t-nov/take-over',
    )
    expect($('[data-testid="change-date"]').getAttribute('href')).toBe(
      '/edit/w-mp4?release=r-nov&back=/wishlist?s=stage',
    )
    expect($('[data-testid="edit"]').getAttribute('href')).toBe('/watchlist/t-nov/edit')
    expect(card('t-dec').textContent).toContain('Amazon · €59.99')
    expect(card('t-2027').textContent).toContain('Q2 2027')
    expect(card('t-tba').textContent).toContain('TBA')
    expect(
      card('t-dec').querySelector('[data-testid="status-badge"]')?.getAttribute('data-status'),
    ).toBe('preordered')
  })

  it('folds a section in with those inside it, or one of them', async () => {
    routes({
      'GET /api/watchlist': [
        ...entries,
        tracking({
          id: 't-undated',
          release: upcoming({ id: 'r-undated', title: 'Ico', release_date: null }),
        }),
      ],
    })
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(7))
    const press = async (section: string) => {
      $(`[data-section="${section}"] [data-testid="section-header"]`).click()
      await settle()
      return $$('[data-item-id]').map((row) => row.dataset.itemId)
    }
    // A date that is merely unknown is none either.
    expect(await press('tba')).toEqual(['t-out', 't-dec', 't-2027', 't-want', 't-nov'])
    expect(await press('2026-11')).toEqual(['t-out', 't-dec', 't-2027', 't-want'])
    expect(await press('wanted')).toEqual(['t-out', 't-dec', 't-2027'])
    expect($$('[data-testid="inner-section"]')).toHaveLength(0)
    // Open again, what was folded in inside still is.
    expect(await press('wanted')).toEqual(['t-out', 't-dec', 't-2027', 't-want'])

    // All at once: opening one then shows what is in it.
    await openMenu($('[data-testid="section-picker"]'))
    $('[data-testid="toggle-all-sections"]').click()
    await settle()
    expect($$('[data-item-id]')).toHaveLength(0)
    expect(await press('wanted')).toHaveLength(4)
  })

  it('shows entries of other members read-only', async () => {
    const calls = routes()
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(6))
    $('[data-testid="scope-all"]').click()
    await settle()
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(7))
    expect(calls.at(-1)?.query.get('mine')).toBe('false')
    const bob = card('t-bob')
    expect(bob.textContent).toContain('by bob')
    expect(bob.textContent).toContain('Library: Games')
    // Read-only: the menu only opens and shows; no status, no removing.
    await openMenu(bob.querySelector('[data-testid="entry-menu"]')!)
    await settle()
    expect($$('[data-testid="set-watching"]')).toHaveLength(0)
    expect($$('[data-testid="delete"]')).toHaveLength(0)
    expect($('[data-testid="edit"]').getAttribute('href')).toBe('/watchlist/t-bob/edit')
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await settle()

    // Deselecting the active toggle keeps the scope.
    $('[data-testid="scope-all"]').click()
    await settle()
    expect($$('[data-testid="item-row"]')).toHaveLength(7)
    $('[data-testid="scope-mine"]').click()
    await settle()
    expect($$('[data-testid="item-row"]')).toHaveLength(6)
  })

  it('marks released entries that already sit in a library instead of offering a take-over', async () => {
    const owned = tracking({
      id: 't-owned',
      owned_in: [{ id: LIB, name: 'Games' }],
      release: upcoming({ id: 'r-owned', title: 'Wolverine', is_released: true }),
    })
    mockApi({ 'GET /api/libraries': libraries, 'GET /api/watchlist': [owned] })
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(1))
    expect(card('t-owned').querySelector('[data-testid="take-over"]')).toBeNull()
    expect(card('t-owned').textContent).toContain('Already in Games')
  })

  it('finds by title, status, platform and shop', async () => {
    routes()
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(6))
    const find = async (text: string) => {
      type('[data-testid="browse-find"]', text)
      await settle()
      return $$('[data-item-id]').map((c) => c.dataset.itemId)
    }
    expect(await find('bought')).toEqual(['t-out', 't-2027'])
    expect(await find('amazon')).toEqual(['t-dec'])
    expect(await find('metroid')).toEqual(['t-nov'])
    expect(await find('nothing like it')).toEqual([])
    expect($('[data-testid="no-match"]').textContent).toContain('Nothing found.')
  })

  it('shows a table without empty columns, and the next step on tiles in the menu', async () => {
    routes()
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(6))
    $('[data-testid="layout-table"]').click()
    await settle()
    expect($$('[data-testid="column-shop"]').length).toBeGreaterThan(0)
    expect($$('[data-testid="column-by"]')).toHaveLength(0)
    expect($$('[data-testid="next-step"]')).toHaveLength(3)
    $('[data-testid="layout-grid"]').click()
    await settle()
    expect($$('[data-testid="next-step"], [data-testid="take-over"]')).toHaveLength(0)
    const tile = $('[data-item-id="t-out"]').parentElement!
    await openMenu(tile.querySelector('[data-testid="entry-menu"]')!)
    expect($('[data-testid="take-over-menu"]').getAttribute('href')).toBe(
      '/watchlist/t-out/take-over',
    )
  })

  it('changes the status from the menu', async () => {
    const calls = routes({
      'PATCH /api/watchlist/:id': (call: { body: unknown }) => ({
        ...entries[2],
        ...(call.body as object),
      }),
    })
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(6))
    // Same value: nothing happens.
    await openMenu(card('t-nov').querySelector('[data-testid="entry-menu"]')!)
    await settle()
    $('[data-testid="set-watching"]').click()
    await settle()
    expect(calls.some((c) => c.method === 'PATCH')).toBe(false)

    await openMenu(card('t-nov').querySelector('[data-testid="entry-menu"]')!)
    await settle()
    $('[data-testid="set-preordered"]').click()
    await settle()
    const patch = calls.find((c) => c.method === 'PATCH')
    expect(patch?.path).toBe('/api/watchlist/t-nov')
    expect(patch?.body).toEqual({ status: 'preordered' })
    expect(toast.success.mock.calls[0]?.[0]).toBe('Status changed: Pre-ordered')
  })

  it('takes the next step with one tap, and back again', async () => {
    let entry = entries.find((e) => e.id === 't-want')!
    mockApi({
      'GET /api/libraries': libraries,
      'GET /api/watchlist': () => [entry],
      'PATCH /api/watchlist/:id': (call: { body: unknown }) =>
        (entry = { ...entry, ...(call.body as object) }),
    })
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-section="wanted"]')).toHaveLength(1))
    $('[data-testid="next-step"]').click()
    await vi.waitFor(() => expect($$('[data-section="onTheWay"]')).toHaveLength(1))
    expect($('[data-testid="take-over"]').textContent).toContain("It's here")

    await vi.waitFor(() => expect(toast.success).toHaveBeenCalledTimes(1))
    const { action } = toast.success.mock.calls[0]![1]!
    expect(action?.label).toBe('Undo')
    action!.onClick()
    await vi.waitFor(() => expect($$('[data-section="wanted"]')).toHaveLength(1))
    // Taking it back offers no further undo.
    await vi.waitFor(() => expect(toast.success).toHaveBeenCalledTimes(2))
    expect(toast.success.mock.calls[1]?.[1]?.action).toBeUndefined()
  })

  it('adds onto the wishlist, for the members only where one may add', async () => {
    routes()
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(6))
    const ui = useUiStore()
    $('[data-testid="add-wish"]').click()
    expect([ui.addOpen, ui.addDestination, ui.addLibraryId]).toEqual([true, 'track', LIB])

    mockApi({ 'GET /api/libraries': [libraries[1]], 'GET /api/watchlist': entries })
    await renderComponent(WishlistView, { url: '/wishlist' })
    await settle()
    $$('[data-testid="add-wish"]').at(-1)!.click()
    expect([useUiStore().addDestination, useUiStore().addLibraryId]).toEqual(['track', ''])
  })

  it('deletes an entry after confirmation', async () => {
    let fail = true
    const calls = routes({
      'DELETE /api/watchlist/:id': () =>
        fail ? { status: 500, body: { detail: 'Boom' } } : { status: 204 },
    })
    await renderComponent(WishlistView, { url: '/wishlist' })
    await vi.waitFor(() => expect($$('[data-testid="item-row"]')).toHaveLength(6))
    await openMenu(card('t-dec').querySelector('[data-testid="entry-menu"]')!)
    await settle()
    $('[data-testid="delete"]').click()
    await settle()
    expect($('[data-testid="confirm-dialog"]').textContent).toContain(
      '“Pokémon Winds” is removed from the wishlist',
    )
    $('[data-testid="confirm-button"]').click()
    await settle()
    expect(toast.error).toHaveBeenCalledWith('Boom')
    fail = false
    $('[data-testid="confirm-button"]').click()
    await settle()
    expect(calls.filter((c) => c.method === 'DELETE').at(-1)?.path).toBe('/api/watchlist/t-dec')
    expect(toast.success).toHaveBeenCalledWith('Removed from the wishlist')
    await vi.waitFor(() => expect($$('[data-testid="confirm-dialog"]')).toHaveLength(0))

    // Cancel closes without deleting.
    await openMenu(card('t-nov').querySelector('[data-testid="entry-menu"]')!)
    await settle()
    $('[data-testid="delete"]').click()
    await settle()
    $$('[data-testid="confirm-dialog"] button')
      .find((b) => b.textContent.includes('Cancel'))!
      .click()
    await settle()
    await vi.waitFor(() => expect($$('[data-testid="confirm-dialog"]')).toHaveLength(0))
    expect(calls.filter((c) => c.method === 'DELETE')).toHaveLength(2)
  })

  it('explains the wishlist when there is nothing yet (German)', async () => {
    mockApi({ 'GET /api/libraries': [], 'GET /api/watchlist': [] })
    await renderComponent(WishlistView, { url: '/wishlist', locale: 'de' })
    await vi.waitFor(() => expect($$('[data-testid="empty"]')).toHaveLength(1))
    expect(pageText()).toContain('Wunschliste')
    expect(pageText()).toContain('Noch keine Wünsche')
    expect(pageText()).toContain('„Auf die Wunschliste“')
  })
})
