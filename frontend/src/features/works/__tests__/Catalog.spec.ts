import { describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeLibrary, makeWork, switchPlatform } from '@/test/fixtures'
import { mockApi, openMenu, renderApp, settle, type ApiCall } from '@/test/utils'
import { useUiStore } from '@/stores/ui'

const q = (selector: string) => document.querySelector(selector) as HTMLElement
const qa = (selector: string) => [...document.querySelectorAll<HTMLElement>(selector)]
const shown = () => qa('[data-item-id]').map((e) => e.dataset.itemId)

const ps5 = { ...switchPlatform, id: 'p-ps5', name: 'PlayStation 5', short_name: 'PS5' }
const game = (id: string, title: string, year: number | null, extra = {}) => ({
  id,
  item_id: null as string | null,
  title,
  year,
  cover_url: null,
  cover_aspect: null,
  cover_from_game: false,
  manufacturer: 'Nintendo',
  platforms: [switchPlatform],
  genres: [],
  series: [],
  developers: [],
  ...extra,
})
const genre = (id: string, name: string, uses: number) => ({
  id,
  name,
  uses,
  image_url: null,
  image_tone: '',
  summary: '',
  country: '',
  founded: null,
})
const inLibrary = (call: ApiCall) => call.query.get('library') === 'lib-1'
const page = (works: unknown[]) => ({
  id: 'g-1',
  name: 'Diving',
  description: '',
  description_language: '',
  descriptions: {},
  image_url: null,
  image_tone: '',
  works,
  published: [],
  related: [],
  company: null,
  franchise: null,
  parts: [],
})
const routes = (copies: unknown[]) => ({
  ...layoutRoutes(makeLibrary()),
  'GET /api/catalog/games': [
    game('w-sea', 'The Sea', 2024, { platforms: [switchPlatform, ps5], genres: ['Diving'] }),
    game('w-apple', 'Apple', null),
  ],
  'GET /api/catalog/works/:id': makeWork(),
  'GET /api/catalog/genres': (call: ApiCall) =>
    inLibrary(call)
      ? [genre('g-1', 'Diving', 2)]
      : [genre('g-1', 'Diving', 1), genre('g-2', 'Racing', 3)],
  'GET /api/catalog/genres/:id': (call: ApiCall) =>
    page(inLibrary(call) ? copies : [game('w-sea', 'The Sea', 2024)]),
})
const both = [
  game('w-sea', 'The Sea', 2024, { item_id: 'i-1' }),
  game('w-sea', 'The Sea', 2026, { item_id: 'i-2', platforms: [ps5] }),
]
const cards = () => qa('[data-testid="term-work"]').map((a) => a.getAttribute('href'))

describe('library and catalog', () => {
  it('shows the copies in a library, the games in the catalog', async () => {
    mockApi(routes(both))
    const { router } = await renderApp('/genres')
    await vi.waitFor(() => expect(shown()).toEqual(['g-1']))
    expect(q('[data-item-id="g-1"]').textContent).toContain('2 items')
    await router.push('/genres/g-1')
    await vi.waitFor(() => expect(cards()).toEqual(['/items/i-1', '/items/i-2']))

    await openMenu('library-switcher')
    q('[data-testid="open-catalog"]').click()
    await vi.waitFor(() => expect(shown()).toEqual(['w-apple', 'w-sea']))
    expect(router.currentRoute.value.path).toBe('/games')
    expect(useUiStore().library).toBe('catalog')
    expect(q('[data-testid="library-switcher"]').textContent).toContain('Catalog')
    // Nothing of a library is offered there.
    expect(q('[data-testid="add-button"]')).toBeNull()
    expect(q('[data-testid="sidebar-tree"]')).toBeNull()

    q('[data-testid="nav-genres"]').click()
    await vi.waitFor(() => expect(shown()).toEqual(['g-1', 'g-2']))
    await router.push('/genres/g-1')
    await vi.waitFor(() => expect(cards()).toEqual(['/works/w-sea']))
    // The start page is the catalog's now, and a library is one pick away.
    await router.push('/')
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('games'))
    await router.push('/l/lib-1')
    await router.push('/genres')
    await vi.waitFor(() => expect(shown()).toEqual(['g-1']))
  })

  it('finds games by what they are, from the field at the top too', async () => {
    mockApi(routes(both))
    const { router } = await renderApp('/games')
    await vi.waitFor(() => expect(shown()).toHaveLength(2))
    const search = q('[data-testid="global-search"]') as HTMLInputElement
    search.value = 'playstation'
    search.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(router.currentRoute.value.query.find).toBe('playstation'))
    await settle()
    expect(shown()).toEqual(['w-sea'])
    await router.push('/genres')
    await settle()
    search.value = 'app'
    search.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/games?find=app'))

    await router.push('/games')
    await openMenu('section-picker')
    q('[data-testid="section-year"]').click()
    await settle()
    expect(qa('[data-testid="section-header"]')).toHaveLength(2)
  })

  it('leads to the catalog from what the library has nothing of', async () => {
    mockApi(routes([]))
    const { router } = await renderApp('/l/lib-1')
    await router.push('/genres/g-1')
    await vi.waitFor(() => expect(q('[data-testid="show-in-catalog"]')).not.toBeNull())
    q('[data-testid="show-in-catalog"]').click()
    await vi.waitFor(() => expect(cards()).toEqual(['/works/w-sea']))
    expect(router.currentRoute.value.path).toBe('/genres/g-1')
  })
})
