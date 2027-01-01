import { beforeEach, describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeItem, makeOverview } from '@/test/fixtures'
import { mockApi, openMenu, renderApp, settle } from '@/test/utils'

const $ = (id: string) => document.querySelector<HTMLElement>(`[data-testid="${id}"]`)
async function click(id: string) {
  $(id)!.click()
  await settle()
}

/** A phone, or a wide window. */
function screen(narrow: boolean) {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: narrow && query.includes('max-width: 767.98px'),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
    addListener: () => {},
    removeListener: () => {},
  }))
}

const routes = (extra: Record<string, unknown> = {}) => ({
  ...layoutRoutes(),
  'GET /api/libraries/lib-1/overviews': [
    makeOverview(),
    makeOverview({ id: 'overview-2', name: 'Shelf' }),
  ],
  'GET /api/libraries/lib-1/tree': { total: 1, total_value: '0', group_by: [], nodes: [] },
  'GET /api/libraries/lib-1/items': { count: 1, items: [makeItem()] },
  ...extra,
})

describe("a page's controls on a phone", () => {
  beforeEach(() => screen(true))

  it('are in a drawer behind one button, which stays open while one chooses', async () => {
    mockApi(routes())
    const { router } = await renderApp('/l/lib-1')
    await vi.waitFor(() => expect($('customize')).not.toBeNull())
    expect($('sort-button')).toBeNull()
    expect($('view-menu')).toBeNull()

    await click('customize')
    for (const id of ['fields-button', 'sort-button', 'section-picker', 'cover-size-l'])
      expect($('customize-drawer')!.contains($(id))).toBe(true)
    await click('layout-list')
    expect(localStorage.getItem('shelvd.layout')).toBe('"list"')
    await openMenu('section-picker')
    await click('section-platform.name')
    expect(router.currentRoute.value.query.s).toBe('platform.name')
    expect($('customize-drawer')).not.toBeNull()
  })

  it('tell of unsaved changes and keep them', async () => {
    const calls = mockApi(routes({ 'PATCH /api/libraries/lib-1/overviews/:id': makeOverview() }))
    await renderApp('/l/lib-1?g=platform.name')
    await vi.waitFor(() => expect($('unsaved-dot')).not.toBeNull())
    await click('customize')
    expect($('save-as-new')).not.toBeNull()
    await click('save-view')
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'PATCH')).toBe(true))
    await vi.waitFor(() => expect($('customize-drawer')).toBeNull())
  })

  it('make way for the question before a view is deleted', async () => {
    mockApi(routes())
    await renderApp('/l/lib-1?v=overview-2')
    await vi.waitFor(() => expect($('customize')).not.toBeNull())
    await click('customize')
    await openMenu('view-menu')
    await click('delete-view')
    await vi.waitFor(() => expect($('confirm-delete-view')).not.toBeNull())
    expect($('customize-drawer')).toBeNull()
  })

  it('leave search and adding in the head of the other pages', async () => {
    mockApi(routes({ 'GET /api/lists': [] }))
    await renderApp('/lists?sort=-name')
    await vi.waitFor(() => expect($('customize')).not.toBeNull())
    expect($('browse-find')).not.toBeNull()
    expect($('new-list')).not.toBeNull()
    await click('customize')
    expect($('customize-drawer')!.contains($('layout-table'))).toBe(true)
  })
})

describe("a page's head", () => {
  it.each([
    ['stays put in a wide window', false],
    ['scrolls along on a phone', true],
  ])('%s', async (_, narrow) => {
    screen(narrow)
    mockApi(routes())
    await renderApp('/l/lib-1')
    await vi.waitFor(() => expect($('browse-title')).not.toBeNull())
    expect(document.querySelectorAll('[data-scroller]')).toHaveLength(1)
    expect($('browse-scroll')!.contains($('browse-title'))).toBe(narrow)
    expect($('customize') !== null).toBe(narrow)
  })
})
