import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { layoutRoutes, makeItem, makeLibrary, makeRelease } from '@/test/fixtures'
import { useUiStore } from '@/stores/ui'
import { type ApiCall, mockApi, renderApp, settle, testUser } from '@/test/utils'

vi.mock('@/features/add/components/CameraScanner.vue', () => ({
  __esModule: true,
  default: {
    emits: ['detect'],
    setup: (_: unknown, { emit }: { emit: (name: 'detect', code: string) => void }) => {
      return () =>
        h('button', {
          'data-testid': 'fake-camera',
          onClick: () => emit('detect', '4012345678901'),
        })
    },
  },
}))

const kart = makeItem({ id: 'i1' })
const zelda = makeItem({ id: 'i2', release: makeRelease({ id: 'r2', title: 'Zelda' }) })
const routes = (found: (q: string) => unknown[]) => ({
  ...layoutRoutes(makeLibrary()),
  'GET /api/libraries/lib-1/tree': { total: 0, total_value: null, group_by: [], nodes: [] },
  'GET /api/libraries/lib-1/loans': [],
  'GET /api/items/i1': kart,
  'GET /api/libraries/lib-1/items': (call: ApiCall) => {
    const items = found(call.query.get('q') ?? '')
    return { count: items.length, items }
  },
})
const phone = (matches: boolean) =>
  vi.stubGlobal('matchMedia', () => ({ matches, addEventListener() {}, removeEventListener() {} }))
const find = (id: string) => document.querySelector<HTMLElement>(`[data-testid="${id}"]`)
async function type(text: string) {
  const field = find('global-search') as HTMLInputElement
  field.dispatchEvent(new Event('focus'))
  field.value = text
  field.dispatchEvent(new Event('input'))
  await vi.waitFor(() => expect(find('search-panel')).not.toBeNull())
}

beforeEach(() => localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

describe('the search on a phone', () => {
  it('lists what the field finds and opens a copy', async () => {
    phone(true)
    const calls = mockApi(routes((q) => (q === 'kart' ? [kart, zelda] : [])))
    const { router } = await renderApp('/l/lib-1')
    await settle()
    await type('kart')
    await vi.waitFor(() =>
      expect(document.querySelectorAll('[data-testid="search-row"]')).toHaveLength(2),
    )
    // Best matches first; what fits by something else than its title is set apart.
    expect(calls.findLast((c) => c.path.endsWith('/items'))!.query.get('sort')).toBe('relevance')
    expect(find('search-others')!.parentElement!.textContent).toContain('Zelda')
    // The page behind it is not searched until asked for.
    expect(router.currentRoute.value.query.q).toBeUndefined()
    expect(find('search-all')!.textContent).toContain('Show all 2 results')
    expect(find('assistant-button')).toBeNull()
    ;(document.querySelector('[data-testid="search-row"]') as HTMLElement).click()
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('item'))
    await settle()
    expect(find('search-panel')!.style.display).toBe('none')
    expect(useUiStore().searches).toEqual(['kart'])
  })

  it('shows the library, filtered, on Enter and offers earlier searches', async () => {
    phone(true)
    mockApi(routes(() => [kart]))
    const { router } = await renderApp('/l/lib-1', {
      user: { ...testUser, preferences: { searches: ['zelda'] } },
    })
    await settle()
    await type('')
    find('search-recent')!.click()
    await vi.waitFor(() =>
      expect(document.querySelectorAll('[data-testid="search-row"]')).toHaveLength(1),
    )
    const field = find('global-search') as HTMLInputElement
    expect(field.value).toBe('zelda')
    field.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
    await vi.waitFor(() => expect(router.currentRoute.value.query.q).toBe('zelda'))
    await settle()
    expect(find('search-panel')!.style.display).toBe('none')
  })

  it('searches a scanned barcode and opens the one copy that has it', async () => {
    phone(true)
    mockApi(routes((q) => (q === '4012345678901' ? [kart] : [])))
    const { router } = await renderApp('/l/lib-1')
    await settle()
    await type('')
    find('search-scan')!.click()
    await vi.waitFor(() => expect(find('fake-camera')).not.toBeNull())
    find('fake-camera')!.click()
    await vi.waitFor(() => expect(router.currentRoute.value.params.itemId).toBe('i1'))
  })

  it('says when nothing is found, and cancelling gives the page back', async () => {
    phone(true)
    mockApi(routes(() => []))
    await renderApp('/l/lib-1')
    await settle()
    await type('nothing')
    await vi.waitFor(() => expect(find('search-none')).not.toBeNull())
    find('search-cancel')!.click()
    await settle()
    expect(find('search-panel')!.style.display).toBe('none')
    expect((find('global-search') as HTMLInputElement).value).toBe('')
  })

  it('takes the search back with the X, before or after opening the view', async () => {
    phone(true)
    mockApi(routes(() => [kart]))
    const { router } = await renderApp('/l/lib-1?q=kart')
    await settle()
    find('search-clear')!.click()
    await vi.waitFor(() => expect(router.currentRoute.value.query.q).toBeUndefined())

    await router.push('/l/lib-1?q=kart')
    await settle()
    find('global-search')!.dispatchEvent(new Event('focus'))
    await vi.waitFor(() => expect(find('search-panel')).not.toBeNull())
    find('search-clear')!.click()
    await vi.waitFor(() => expect(router.currentRoute.value.query.q).toBeUndefined())
    // Still open, to look for something else; cancelling doesn't bring the old words back.
    expect(find('search-panel')!.style.display).not.toBe('none')
    find('search-cancel')!.click()
    await settle()
    expect((find('global-search') as HTMLInputElement).value).toBe('')
    expect(router.currentRoute.value.query.q).toBeUndefined()
  })

  it('stays the plain field with a mouse', async () => {
    phone(false)
    mockApi(routes(() => [kart]))
    const { router } = await renderApp('/l/lib-1')
    await settle()
    const field = find('global-search') as HTMLInputElement
    field.dispatchEvent(new Event('focus'))
    field.value = 'kart'
    field.dispatchEvent(new Event('input'))
    await vi.waitFor(() => expect(router.currentRoute.value.query.q).toBe('kart'))
    expect(find('search-panel')).toBeNull()
  })
})
