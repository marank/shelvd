import { describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeItem, makeLibrary, makeRelease, makeWork } from '@/test/fixtures'
import { mockApi, renderComponent } from '@/test/utils'

const release = makeRelease({
  id: 'rel-1',
  work_id: 'work-1',
  age_rating: 'USK 0',
  minimum_age: 0,
  product_code: 'LA-H-AAAAA-EUR',
  release_number: 7,
})
const upcoming = makeRelease({
  id: 'rel-2',
  work_id: 'work-1',
  title: 'Mario Kart 9',
  release_date: '2099-07-01',
  release_precision: 'quarter',
  is_released: false,
  platform: { ...release.platform, id: 'sw2', name: 'Nintendo Switch 2', short_name: 'Switch 2' },
})
const copy = makeItem({
  id: 'item-1',
  release,
  location: {
    id: 'l1',
    name: 'Box',
    path: 'Office › Box',
    trail: [
      { name: 'Office', kind: 'room' },
      { name: 'Box', kind: 'box' },
    ],
  },
  owner: { id: 'p1', name: 'Lena' },
  condition: 'good',
  played: {
    status: 'finished',
    completed: false,
    finished_on: null,
    anywhere: 'finished',
    rating: null,
  },
  status: 'sold',
  format: 'digital',
  notes: 'With DLC',
  current_value: '89.90',
  tags: ['Steelbook'],
  title: 'MK8 (mine)',
  active_loan: {
    id: 'loan-1',
    borrower: { id: 'p2', name: 'Max' },
    lent_on: '2026-01-01',
    due_on: '2000-01-01',
  },
})

function routes(role = 'owner', extra: Record<string, unknown> = {}) {
  return {
    ...layoutRoutes(makeLibrary({ role })),
    'GET /api/libraries/lib-1/tree': { total: 0, group_by: [], nodes: [] },
    'GET /api/catalog/works/work-1': makeWork({
      summary: 'A'.repeat(400),
      series: [{ id: 'series-mk', name: 'Mario Kart' }],
      releases: [release, upcoming],
    }),
    'GET /api/libraries/lib-1/items': { count: 1, items: [copy] },
    'GET /api/watchlist': [
      {
        id: 'tr-1',
        release: upcoming,
        releases: [upcoming],
        status: 'preordered',
        library: { id: 'lib-1', name: 'Meine Spiele' },
        user: 'bob',
        is_mine: false,
        owned_in: [],
        shop: '',
        price: null,
        ordered_on: null,
        notes: '',
        created_at: '2026-01-01T00:00:00Z',
      },
    ],
    ...extra,
  }
}

describe('a copy opened from the explorer', () => {
  it("changes the person's own status and rating right there, whatever their role", async () => {
    const { default: CopyColumn } = await import('@/features/explorer/components/CopyColumn.vue')
    const platform = release.platform
    const calls = mockApi(
      routes('viewer', {
        'GET /api/play': [],
        'GET /api/play/ratings/work-1': { work_id: 'work-1', rating: 7 },
        'PUT /api/play/ratings/work-1': { work_id: 'work-1', rating: 8 },
        [`PUT /api/play/work-1/${platform.id}`]: {
          platform,
          status: 'started',
          completed: false,
          finished_on: null,
          manual: true,
        },
      }),
    )
    await renderComponent(CopyColumn, { props: { libraryId: 'lib-1', item: copy } })
    const own = document.querySelector('[data-testid="play-quick"]')!
    await vi.waitFor(() =>
      expect(own.querySelector('[data-testid="play-rate-shown"]')!.textContent).toBe('7'),
    )
    // Said once: not among the copy's fields as well.
    expect(document.querySelector('[data-field="play.status"]')).toBeNull()
    const put = () => calls.filter((c) => c.method === 'PUT').map((c) => c.body)
    own.querySelectorAll<HTMLElement>('[data-testid="play-rate"]')[7]!.click()
    await vi.waitFor(() => expect(put()).toEqual([{ rating: 8 }]))
    const status = own.querySelector<HTMLSelectElement>('[data-testid="play-status"]')!
    status.value = 'started'
    status.dispatchEvent(new Event('change'))
    await vi.waitFor(() => expect(put()[1]).toMatchObject({ status: 'started' }))
  })

  it('shows game, release and copy in one piece', async () => {
    const sibling = makeItem({ id: 'item-0', release: upcoming, current_value: '10.00' })
    const { default: CopyColumn } = await import('@/features/explorer/components/CopyColumn.vue')
    const calls = mockApi(
      routes('owner', {
        'GET /api/libraries/lib-1/items': { count: 2, items: [sibling, copy] },
        'GET /api/lookup/providers': [
          { name: 'opencritic', label: 'OpenCritic', kind: 'facts', enabled: true },
        ],
        'POST /api/catalog/works/:id/facts/refresh': { refreshed: false },
      }),
    )
    await renderComponent(CopyColumn, { props: { libraryId: 'lib-1', item: copy } })
    // Opening a copy refreshes its game's stale play times and scores.
    await vi.waitFor(() =>
      expect(calls.some((c) => c.path === '/api/catalog/works/work-1/facts/refresh')).toBe(true),
    )
    const stats = () => document.querySelector('[data-testid="hero-stats"]')?.textContent ?? ''
    expect(stats()).not.toContain('Total value')
    // Where it is and what it's worth, as icons and values; the note below.
    const own = document.querySelector('[data-testid="column-own"]')!.textContent
    expect(own).toContain('Office › Box')
    expect(own).toContain('89.90')
    expect(own).toContain('With DLC')
    // Lent: the loan shows (only then).
    expect(document.querySelector('[data-testid="active-loan"]')!.textContent).toContain('Max')
    // The editor is told to lead back here, not to the copy's page.
    document
      .querySelector('[data-testid="copy-column"] [aria-haspopup="menu"]')!
      .dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
    await vi.waitFor(() =>
      expect(document.querySelector('[data-testid="edit-copy"]')?.getAttribute('href')).toContain(
        'item=item-1&back=/',
      ),
    )
    // The library's copies of the game, the clicked one marked; another selects it.
    await vi.waitFor(() =>
      expect(document.querySelectorAll('[data-testid="column-copy"]')).toHaveLength(2),
    )
    const rows = [...document.querySelectorAll('[data-testid="column-copy"]')]
    expect(rows.find((r) => r.getAttribute('aria-current'))!.textContent).toContain('PAL')
    expect(rows.find((r) => !r.getAttribute('aria-current'))!.getAttribute('href')).toContain(
      'item=item-0',
    )
    // One list for the rest, terms linked, nothing twice; releases one link away, no grid.
    const details = document.querySelector('[data-testid="column-details"]')!
    const fields = [...details.querySelectorAll('[data-field]')].map((e) =>
      e.getAttribute('data-field'),
    )
    expect(details.textContent).toContain('USK 0')
    expect(fields).toEqual(expect.arrayContaining(['publisher.name', 'release.product_code']))
    expect(new Set(fields).size).toBe(fields.length)
    expect(fields).not.toContain('location.path')
    expect(fields).not.toContain('release.number')
    expect(document.querySelector('[data-testid="item-suffix"]')!.textContent).toBe('#7')
    await vi.waitFor(() =>
      expect(document.querySelector('[data-testid="column-releases"]')!.textContent).toContain(
        'releases',
      ),
    )
    expect(document.querySelector('[data-testid="column-series"]')!.getAttribute('href')).toBe(
      '/series/series-mk',
    )
    expect(document.querySelector('[data-testid="release-grid"]')).toBeNull()
  })
})
