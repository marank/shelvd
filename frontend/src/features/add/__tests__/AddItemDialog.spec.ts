import { beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'
import type { Release } from '@/api/types'
import { useUiStore, type AddDestination, type AddMode } from '@/stores/ui'
import { layoutRoutes, makeLibrary } from '@/test/fixtures'
import {
  mockApi,
  pageText,
  plainUser,
  renderApp,
  renderComponent,
  settle,
  testUser,
  type ApiCall,
} from '@/test/utils'
import AddItemDialog from '../components/AddItemDialog.vue'
import {
  $,
  $$,
  baseRoutes,
  candidate,
  click,
  item,
  LIB,
  lookup,
  ps5,
  release,
  submit,
  switchPlatform,
  type,
} from './fixtures'

const camera = vi.hoisted(() => ({ detect: null as null | ((code: string) => void) }))
vi.mock('../components/CameraScanner.vue', async () => {
  const { defineComponent, h } = await import('vue')
  return {
    __esModule: true,
    default: defineComponent({
      props: { fill: Boolean },
      emits: ['detect'],
      setup(_, { emit }) {
        camera.detect = (code) => emit('detect', code)
        return () => h('div', { 'data-testid': 'camera' })
      },
    }),
  }
})

/** The library's copies as they are created. */
const saves = (r: Release = release()) => ({
  'POST /api/catalog/releases/:id/barcodes': r,
  'POST /api/libraries/:id/items': (call: { body: unknown }) => ({
    status: 201,
    body: { ...item(r, `i-${(call.body as { release_id: string }).release_id}`), release: r },
  }),
})
const found = (...candidates: unknown[]) => ({
  query: 'x',
  platform_id: null,
  candidates,
  errors: [],
})

function phone() {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: query.includes('max-width') || query.includes('hover: none'),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}

async function open(
  options: { mode?: AddMode; to?: AddDestination; library?: string; user?: typeof plainUser } = {},
) {
  const ctx = await renderComponent(AddItemDialog, {
    url: '/',
    ...(options.user && { user: options.user }),
  })
  useUiStore().openAdd(options.library ?? LIB, options.mode, options.to)
  await settle()
  return ctx
}

async function tab(name: 'code' | 'title') {
  const trigger = $(`[data-testid="tab-${name}"]`)
  if (trigger.dataset.state === 'active') return
  trigger.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, button: 0 }))
  trigger.click()
  await settle()
}

async function scan(code = '0045496420055') {
  if ($$('[data-testid="add-drawer"][data-up="true"]').length) await closeDrawer()
  if ($$('[data-testid="page-back"]').length) click('[data-testid="page-back"]')
  await nextTick()
  await tab('code')
  type('[data-testid="search-input"]', code)
  await nextTick()
  submit('[data-testid="search-form"]')
  await settle()
}

async function search(text: string) {
  if ($$('[data-testid="add-drawer"][data-up="true"]').length) await closeDrawer()
  // The second page takes titles only.
  if (!$$('[data-testid="page-back"]').length) await tab('title')
  type('[data-testid="search-input"]', text)
  await nextTick()
  await vi.waitFor(
    () => expect($$('[data-testid="own-open"], [data-testid="own-game"]')).toHaveLength(1),
    { timeout: 2000 },
  )
}

/** Opens the drawer unless it is open. */
async function drawer(name: 'defaults' | 'list') {
  if ($$('[data-testid="add-drawer"][data-up="true"]').length) return
  click(`[data-testid="open-${name}"]`)
  await settle()
}
async function closeDrawer() {
  $(`[data-testid="add-drawer"][data-up="true"] > button`).click()
  await settle()
}
/** What the list holds, looked up in its drawer. */
async function drafts() {
  if ($$('[data-testid="add-drawer"][data-up="true"]').length)
    return $$('[data-testid="draft"]').map((e) => e.textContent)
  await drawer('list')
  const texts = $$('[data-testid="draft"]').map((e) => e.textContent)
  await closeDrawer()
  return texts
}
async function platform(name: string) {
  await drawer('defaults')
  click(button(name))
  await nextTick()
  await closeDrawer()
}
async function edit() {
  await drawer('list')
  click($$('[data-testid="draft-edit"]')[0]!)
  await settle()
}
async function save() {
  await drawer('list')
  click('[data-testid="save"]')
  await settle()
  await settle()
}
const posts = (calls: ApiCall[], path: string) =>
  calls.filter((c) => c.method === 'POST' && c.path === path).map((c) => c.body)
const button = (text: string) => $$('button').find((b) => b.textContent.trim() === text)!
const ITEMS = `/api/libraries/${LIB}/items`

beforeEach(() => {
  localStorage.clear()
  camera.detect = null
})

describe('adding games', () => {
  it('takes an unknown barcode along to the game picked for it, ready for the next', async () => {
    const imported = release({ id: 'r-2', title: 'Zelda', barcodes: ['4902370550733'] })
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ code: '4902370550733' }),
      'GET /api/catalog/releases': [],
      'GET /api/lookup/search': found(candidate({ title: 'Zelda' })),
      'POST /api/lookup/import': { status: 201, body: imported },
      ...saves(imported),
    })
    await open()
    await scan(' 4902370550733 ')
    expect($('[data-testid="scanned"]').textContent).toContain('4902370550733')
    expect(pageText()).toContain('Which game is this?')
    expect(document.activeElement).toBe($('[data-testid="search-input"]'))

    await search('zelda')
    click('[data-testid="game-row"]')
    await settle()
    // Only the list is kept: nothing is saved before it is asked for, not even in the catalog.
    expect(calls.filter((c) => c.method !== 'GET').map((c) => c.method)).toEqual(['PUT'])
    expect((await drafts())[0]).toContain('with barcode')
    expect($('[data-testid="list-count"]').textContent).toBe('1')
    expect($('[data-testid="latest"]').textContent).toContain('Zelda')
    expect($$('[data-testid="page-back"]')).toHaveLength(0)
    expect(($('[data-testid="search-input"]') as HTMLInputElement).value).toBe('')
    expect($$('[data-testid="scanned"]')).toHaveLength(0)
    await save()
    expect(posts(calls, '/api/lookup/import')).toEqual([
      {
        provider: 'igdb',
        external_id: '42',
        platform_id: switchPlatform.id,
        region: 'pal',
        barcode: null,
      },
    ])
    expect(posts(calls, '/api/catalog/releases/r-2/barcodes')).toEqual([{ code: '4902370550733' }])
    expect(posts(calls, ITEMS)).toMatchObject([{ release_id: 'r-2', format: 'physical' }])
    expect(useUiStore().addOpen).toBe(false)
  })

  it('asks for the game first, then for its platform', async () => {
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/catalog/releases': [release()],
      'GET /api/lookup/search': found(
        candidate({ work_id: 'w-1', platform_id: ps5.id, region: 'jp' }),
      ),
      'POST /api/lookup/import': { status: 201, body: release({ id: 'r-5', platform: ps5 }) },
      ...saves(),
    })
    await open()
    await search('mario')
    expect($$('[data-testid="game-row"]')).toHaveLength(1)
    expect($('[data-testid="game-row"]').textContent).toContain('Switch, PS5')
    click('[data-testid="game-row"]')
    await nextTick()
    expect(pageText()).toContain('For which platform?')
    click(button('Other game'))
    await nextTick()
    click('[data-testid="game-row"]')
    await nextTick()
    click($$('[data-testid="game-option"]')[1]!)
    await settle()
    await save()
    expect(posts(calls, '/api/lookup/import')).toMatchObject([
      { platform_id: ps5.id, region: 'jp', barcode: null },
    ])
  })

  it('keeps the chosen platform for the next games', async () => {
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/libraries/:id/tree': {
        total: 3,
        total_value: '0',
        group_by: ['platform.name'],
        nodes: [
          {
            field: 'platform.name',
            key: ps5.id,
            label: 'PlayStation 5',
            count: 3,
            value: '0',
            children: [],
          },
        ],
      },
      'GET /api/catalog/releases': (call: ApiCall) =>
        call.query.get('platform') === ps5.id ? [] : [release()],
      'GET /api/lookup/search': found(candidate({ platform_id: switchPlatform.id })),
      ...saves(),
    })
    await open()
    // The library's most frequent platform comes first.
    await drawer('defaults')
    const platforms = () => $$('[data-testid="platforms"] button').map((b) => b.textContent.trim())
    expect(platforms()).toEqual(['All', 'PS5', 'Switch', 'More'])
    await platform('Switch')
    await search('mario')
    expect($('[data-testid="pick-platform"]').textContent).toContain('Switch')
    click('[data-testid="game-row"]')
    await settle()
    expect(await drafts()).toHaveLength(1)
    await drawer('defaults')
    expect(button('Switch').getAttribute('aria-pressed')).toBe('true')

    // Nothing for that platform: look everywhere.
    click('[data-testid="platform-more"]')
    await nextTick()
    expect($('[data-testid="platform-more"]').getAttribute('aria-expanded')).toBe('true')
    click(button('PS5'))
    await nextTick()
    expect($('[data-testid="platform-more"]').getAttribute('aria-expanded')).toBe('false')
    await search('mario')
    expect($('[data-testid="no-hits"]').textContent).toContain('No results for PS5')
    click('[data-testid="search-everywhere"]')
    await vi.waitFor(() => expect($$('[data-testid="game-row"]').length).toBeGreaterThan(0))
    expect(calls.some((c) => c.query.get('platform') === switchPlatform.id)).toBe(true)
  })

  it('names several releases on one platform by what sets them apart', async () => {
    const calls = mockApi({
      ...baseRoutes(false),
      'GET /api/catalog/releases': [
        release(),
        release({ id: 'r-ltd', edition: 'Limited' }),
        release({ id: 'r-ps5', platform: ps5 }),
      ],
      'GET /api/libraries/:id/owned': [{ release_id: 'r-1', work_id: 'w-1', copies: 1 }],
      ...saves(),
    })
    await open()
    await search('mario')
    expect($$('[data-testid="owned-hint"]')).toHaveLength(1)
    click('[data-testid="game-row"]')
    await nextTick()
    const labels = $$('[data-testid="game-option"]').map((o) => o.textContent.trim())
    expect(labels[0]).toMatch(/^Switch · /)
    expect(labels[1]).toContain('Limited')
    expect(labels[2]).toBe('PS5')
    click('[data-testid="page-back"]')
    await nextTick()
    await platform('Switch')
    await search('mario')
    await vi.waitFor(() => expect($('[data-testid="game-row"]').textContent).not.toContain('PS5'))
    click('[data-testid="game-row"]')
    await nextTick()
    expect(pageText()).toContain('Which release is it?')
    click($$('[data-testid="game-option"]')[1]!)
    await settle()
    await save()
    expect(posts(calls, ITEMS)).toMatchObject([{ release_id: 'r-ltd' }])
  })

  it('lists a known barcode at once, and asks before it is in the list twice', async () => {
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ known: [release()] }),
      'GET /api/libraries/:id/owned': [{ release_id: 'r-1', work_id: 'w-1', copies: 1 }],
      ...saves(),
    })
    await open()
    await scan()
    expect(await drafts()).toHaveLength(1)
    expect((await drafts())[0]).toContain('recognised automatically')
    expect((await drafts())[0]).toContain('Already in your collection')
    expect($('[data-testid="latest"]').textContent).toContain('Already in your collection')

    await scan()
    expect($('[data-testid="scanned-known"]').textContent).toContain('Already in New arrivals')
    // A hand scanner can go on typing.
    expect(document.activeElement).toBe($('[data-testid="search-input"]'))
    await scan()
    click(button('Keep scanning'))
    await nextTick()
    expect(await drafts()).toHaveLength(1)
    await scan()
    click('[data-testid="add-another"]')
    await settle()
    expect(await drafts()).toHaveLength(2)
    await save()
    expect(posts(calls, ITEMS)).toHaveLength(2)
  })

  it('lets you choose when several releases carry the barcode', async () => {
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({
        known: [release(), release({ id: 'r-b', platform: ps5 })],
      }),
      ...saves(),
    })
    await open()
    await scan()
    click(button('Discard barcode'))
    await nextTick()
    await scan()
    click($$('[data-testid="known-release"]')[1]!)
    await settle()
    await save()
    expect(posts(calls, ITEMS)).toMatchObject([{ release_id: 'r-b' }])
  })

  it('enters a game no source knows on the spot', async () => {
    const own = release({ id: 'r-own', title: 'Moon Garden', barcodes: ['4902370550733'] })
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ code: '4902370550733' }),
      'GET /api/catalog/releases': [],
      'GET /api/lookup/search': found(),
      'POST /api/catalog/releases': { status: 201, body: own },
      ...saves(own),
    })
    const { router } = await open()
    await scan('4902370550733')
    await search('Moon Garden')
    expect($('[data-testid="no-hits"]').textContent).toContain('No results')
    click('[data-testid="own-platform"]')
    await settle()
    await scan('4902370550733')
    // Saved together, both are copies of the one game.
    click('[data-testid="add-another"]')
    await settle()
    await search('Moon Garden')
    type('[data-testid="own-game"] select', ps5.id)
    await settle()
    await edit()
    type('#draft-region', 'jp')
    type('#draft-edition', 'Deluxe')
    await nextTick()
    submit('[data-testid="draft-form"]')
    await settle()
    expect((await drafts())[0]).toContain('PS5 · Deluxe')
    await save()
    expect(posts(calls, '/api/catalog/releases')).toMatchObject([
      { title: 'Moon Garden', platform_id: switchPlatform.id },
      { platform_id: ps5.id, region: 'jp', edition: 'Deluxe' },
    ])
    expect(posts(calls, ITEMS)).toHaveLength(3)
    // A game in hand has no known date, but it is out.
    expect(posts(calls, '/api/watchlist')).toHaveLength(0)

    useUiStore().openAdd(LIB)
    await settle()
    await scan('4902370550733')
    await search('Moon Garden')
    click('[data-testid="own-full"]')
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('release-new'))
    expect(router.currentRoute.value.query).toEqual({
      title: 'Moon Garden',
      barcode: '4902370550733',
    })
  })

  it('offers entering it by hand beside results too', async () => {
    mockApi({ ...baseRoutes(false), 'GET /api/catalog/releases': [release()] })
    await open()
    await platform('Switch')
    await search('mario')
    click('[data-testid="own-open"]')
    await nextTick()
    // The platform is set already.
    expect($$('[data-testid="own-platform"]').map((b) => b.textContent.trim())).toEqual(['Switch'])
    expect($$('[data-testid="own-game"] select')).toHaveLength(0)
  })

  it('keeps the list until it is saved', async () => {
    mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ known: [release()] }),
    })
    await open()
    await scan()
    click('[data-testid="add-close"]')
    await settle()
    expect($('[data-testid="confirm-dialog"]').textContent).toContain(
      "1 game in New arrivals isn't",
    )
    expect(useUiStore().addOpen).toBe(true)
    click('[data-testid="confirm-button"]')
    await settle()
    expect(useUiStore().addOpen).toBe(false)
    // Another library has a list of its own.
    useUiStore().openAdd('lib-2')
    await settle()
    expect(await drafts()).toHaveLength(0)
    useUiStore().addOpen = false
    await settle()
    useUiStore().openAdd(LIB)
    await settle()
    expect(await drafts()).toHaveLength(1)
    await drawer('list')
    click('[data-testid="draft-remove"]')
    await settle()
    expect(await drafts()).toHaveLength(0)
    expect($$('[data-testid="list-empty"]')).toHaveLength(1)
    expect($$('[data-testid="save"]')).toHaveLength(0)
  })

  it('asks before it closes only with something under way', async () => {
    mockApi({ ...baseRoutes(), 'GET /api/lookup/barcode/:code': lookup({ code: '4902370550733' }) })
    await open()
    await scan('4902370550733')
    click('[data-testid="add-close"]')
    await settle()
    expect($('[data-testid="confirm-dialog"]').textContent).toContain('is lost')
    click(button('Cancel'))
    await settle()
    expect($$('[data-testid="scanned"]')).toHaveLength(1)
    click('[data-testid="page-back"]')
    await settle()
    click('[data-testid="add-close"]')
    await settle()
    expect(useUiStore().addOpen).toBe(false)
  })

  it('has the list on every device, and what the browser had is taken along', async () => {
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ known: [release()] }),
    })
    const first = await open()
    await scan()
    const { payload } = calls.find((c) => c.method === 'PUT')!.body as { payload: object }
    first.wrapper.unmount()
    // What the server gives isn't trusted blindly, nor what lies in the browser.
    const key = `shelvd.add-list.v1.${testUser.id}.${LIB}`
    localStorage.setItem(key, JSON.stringify([{ ...payload, id: 'old', title: 'Kept here' }]))
    const second = await open()
    expect(await drafts()).toHaveLength(2)
    expect(localStorage.getItem(key)).toBeNull()
    second.wrapper.unmount()
    localStorage.setItem(key, '[{"id":"x"},null]')
    await open()
    expect((await drafts()).join()).toContain('Kept here')
    expect(await drafts()).toHaveLength(2)
  })

  it('does not save again what another device has saved', async () => {
    const routes = baseRoutes()
    const calls = mockApi({
      ...routes,
      ...saves(),
      'GET /api/lookup/barcode/:code': lookup({ known: [release()] }),
    })
    await open()
    await scan()
    const { path } = calls.find((c) => c.method === 'PUT')!
    await fetch(`http://localhost${path}`, { method: 'DELETE' })
    await save()
    expect(posts(calls, ITEMS)).toHaveLength(0)
    expect(await drafts()).toHaveLength(0)
  })

  it('says when the list could not be kept, and keeps it on screen', async () => {
    let down = true
    const routes = baseRoutes()
    const put = routes['PUT /api/drafts/:key'] as (...args: unknown[]) => unknown
    mockApi({
      ...routes,
      'PUT /api/drafts/:key': (...args: unknown[]) =>
        down ? { status: 503, body: { detail: 'Down.' } } : put(...args),
      'GET /api/lookup/barcode/:code': lookup({ known: [release()] }),
    })
    await open()
    await scan()
    await drawer('list')
    expect($('[data-testid="list-error"]').textContent).toContain('Down.')
    await closeDrawer()
    click('[data-testid="add-close"]')
    await settle()
    expect($('[data-testid="confirm-dialog"]').textContent).toContain('1 game is lost')
    click('[data-testid="confirm-button"]')
    await settle()
    // Opened again it is sent once more.
    down = false
    useUiStore().openAdd(LIB)
    await settle()
    expect(await drafts()).toHaveLength(1)
    expect($$('[data-testid="list-error"]')).toHaveLength(0)
  })

  it('keeps what fails in the list and imports it only once', async () => {
    let fail = true
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ known: [release({ id: 'r-ok' })] }),
      'GET /api/catalog/releases': [],
      'GET /api/lookup/search': found(candidate()),
      'POST /api/lookup/import': { status: 201, body: release() },
      'POST /api/libraries/:id/items': (call: ApiCall) =>
        fail && (call.body as { release_id: string }).release_id === 'r-1'
          ? { status: 500, body: { detail: 'Try later.' } }
          : { status: 201, body: item(release()) },
    })
    await open()
    await scan()
    await search('zelda')
    click('[data-testid="game-row"]')
    await settle()
    await save()
    expect(await drafts()).toHaveLength(1)
    expect((await drafts())[0]).toContain('Try later.')
    expect(useUiStore().addOpen).toBe(true)
    fail = false
    await save()
    expect(useUiStore().addOpen).toBe(false)
    expect(posts(calls, '/api/lookup/import')).toHaveLength(1)
  })

  it('stays open while saving', async () => {
    let answer: (value: unknown) => void = () => {}
    mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ known: [release()] }),
      'POST /api/libraries/:id/items': () => new Promise((resolve) => (answer = resolve)),
    })
    await open()
    await scan()
    await save()
    expect($('[data-testid="save"]').textContent).toContain('Saving')
    document.activeElement!.dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }),
    )
    await settle()
    expect(useUiStore().addOpen).toBe(true)
    answer(item(release()))
    await vi.waitFor(() => expect(useUiStore().addOpen).toBe(false))
  })

  it('saves the game even if its barcode cannot be kept', async () => {
    mockApi({
      ...baseRoutes(false),
      'GET /api/lookup/barcode/:code': lookup({ code: '4902370550733' }),
      'GET /api/catalog/releases': [release()],
      ...saves(),
      'POST /api/catalog/releases/:id/barcodes': { status: 409, body: { detail: 'Taken.' } },
    })
    await open()
    await scan('4902370550733')
    await search('mario')
    click('[data-testid="game-row"]')
    await settle()
    await save()
    expect(await drafts()).toHaveLength(0)
    expect(useUiStore().addOpen).toBe(true)
    expect($('[data-testid="save-notes"]').textContent).toContain('barcode not added. Taken.')
  })

  it('drops a misread code but keeps one that just could not be looked up', async () => {
    let status = 400
    mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': () => ({ status, body: { detail: 'No valid barcode.' } }),
    })
    await open()
    await scan('12345678')
    expect($('[data-testid="scan-error"]').textContent).toContain('No valid barcode.')
    expect($$('[data-testid="scanned"]')).toHaveLength(0)
    status = 500
    await scan('4902370550733')
    expect($$('[data-testid="scanned"]')).toHaveLength(1)
    click('[data-testid="page-back"]')
    await nextTick()
    expect($$('[data-testid="scanned"], [data-testid="scan-error"]')).toHaveLength(0)
  })

  it('shows only the latest barcode, whichever answer comes last', async () => {
    let answer: (value: unknown) => void = () => {}
    mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': (_: ApiCall, { code }: Record<string, string>) =>
        code === '11111111'
          ? new Promise((resolve) => (answer = resolve))
          : lookup({ code: '4902370550733' }),
      ...saves(),
    })
    await open()
    await scan('11111111')
    await scan('4902370550733')
    answer(lookup({ known: [release()] }))
    await settle()
    expect($('[data-testid="scanned"]').textContent).toContain('4902370550733')
    click('[data-testid="page-back"]')
    await nextTick()
    expect(await drafts()).toHaveLength(0)
  })

  it('adds with Enter only when there is one choice', async () => {
    mockApi({
      ...baseRoutes(false),
      'GET /api/catalog/releases': (call: ApiCall) =>
        call.query.get('q') === 'kart'
          ? [release()]
          : [release(), release({ id: 'r-2', work_id: 'w-2' })],
      ...saves(),
    })
    await open()
    await search('mario')
    submit('[data-testid="search-form"]')
    await settle()
    expect($$('[data-testid="page-back"]')).toHaveLength(1)
    type('[data-testid="search-input"]', 'kart')
    await nextTick()
    await vi.waitFor(() => expect($$('[data-testid="game-row"]')).toHaveLength(1))
    submit('[data-testid="search-form"]')
    await settle()
    expect(await drafts()).toHaveLength(1)
  })

  it('says what the search could not reach', async () => {
    mockApi({
      ...baseRoutes(),
      'GET /api/catalog/releases': [release()],
      'GET /api/lookup/search': { ...found(), errors: ['igdb'] },
    })
    await open()
    await search('mario')
    expect($('[data-testid="search-error"]').textContent).toContain('igdb')
    expect($$('[data-testid="igdb-off"]')).toHaveLength(0)
  })

  it('explains that the online search is off, with the way to it for admins only', async () => {
    mockApi({
      ...baseRoutes(false),
      'GET /api/catalog/releases': { status: 500, body: { detail: 'Down.' } },
    })
    await open()
    await search('mario')
    expect($('[data-testid="search-error"]').textContent).toContain('Down.')
    expect($$('[data-testid="igdb-off"] a')).toHaveLength(1)
    click('[data-testid="igdb-off"] a')
    expect(useUiStore().addOpen).toBe(false)
  })

  it('hides the way to the integrations from others', async () => {
    mockApi({ ...baseRoutes(false), 'GET /api/catalog/releases': [] })
    await open({ user: plainUser })
    await search('mario')
    expect($$('[data-testid="igdb-off"]')).toHaveLength(1)
    expect($$('[data-testid="igdb-off"] a')).toHaveLength(0)
  })
})

describe('details', () => {
  it('gives the settings to every game from then on, and changes one afterwards', async () => {
    const calls = mockApi({
      ...baseRoutes(),
      'GET /api/lookup/barcode/:code': lookup({ known: [release()] }),
      ...saves(),
    })
    await open()
    await drawer('defaults')
    type('#defaults-location', 'loc-1')
    click('[data-testid="defaults-more"]')
    await settle()
    expect(($('#item-location') as HTMLSelectElement).value).toBe('loc-1')
    type('#item-condition', 'good')
    await nextTick()
    submit('[data-testid="defaults"]')
    await settle()
    expect($$('[data-testid="add-drawer"][data-up="true"]')).toHaveLength(0)
    expect($('[data-testid="defaults-summary"]').textContent).toBe(
      'All platforms · Shelf · Physical',
    )
    await scan()
    expect((await drafts())[0]).toContain('Shelf')

    await edit()
    type('#item-price', ' 19,99 ')
    await nextTick()
    // Going back changes nothing.
    click('[data-testid="panel-back"]')
    await settle()
    await edit()
    expect(($('#item-price') as HTMLInputElement).value).toBe('')
    // A release of the catalog keeps its region.
    expect($$('#draft-region')).toHaveLength(0)
    type('#item-price', ' 19,99 ')
    type('#item-format', 'digital')
    type('#item-notes', ' gift ')
    await nextTick()
    submit('[data-testid="draft-form"]')
    await settle()
    expect((await drafts())[0]).toContain('Digital')
    await save()
    expect(posts(calls, ITEMS)).toMatchObject([
      {
        location_id: 'loc-1',
        condition: 'good',
        format: 'digital',
        purchase_price: '19.99',
        notes: 'gift',
      },
    ])
  })

  it('puts a game that is not out yet on the wishlist, unless its box was scanned', async () => {
    const upcoming = release({ id: 'r-up', release_date: '2999-01-01', is_released: false })
    const calls = mockApi({
      ...baseRoutes(false),
      'GET /api/catalog/releases': [upcoming],
      'GET /api/lookup/barcode/:code': lookup({ known: [upcoming] }),
      'POST /api/watchlist': {
        status: 201,
        body: { id: 't-1', release: upcoming, status: 'preordered' },
      },
      ...saves(),
    })
    await open()
    await scan()
    expect((await drafts())[0]).not.toContain('Wishlist')
    await search('metroid')
    click('[data-testid="game-row"]')
    await settle()
    expect((await drafts())[0]).toContain('Wishlist')
    await edit()
    type('#track-status', 'preordered')
    await nextTick()
    submit('[data-testid="draft-form"]')
    await settle()
    await save()
    expect(posts(calls, '/api/watchlist')).toMatchObject([
      { release_id: 'r-up', status: 'preordered', library_id: LIB },
    ])
    expect(posts(calls, ITEMS)).toHaveLength(1)
  })

  it('puts everything on the wishlist when opened from there, also without a library', async () => {
    const calls = mockApi({
      ...baseRoutes(false),
      'GET /api/catalog/releases': [release()],
      'POST /api/watchlist': {
        status: 201,
        body: { id: 't-1', release: release(), status: 'watching' },
      },
    })
    await open({ to: 'track', library: '' })
    expect($('[data-testid="defaults-summary"]').textContent).toContain('Wishlist')
    await drawer('defaults')
    expect(pageText()).toContain('Everything goes to the wishlist.')
    expect($$('#defaults-location')).toHaveLength(0)
    await search('mario')
    click('[data-testid="game-row"]')
    await settle()
    await drawer('defaults')
    click('[data-testid="defaults-more"]')
    await settle()
    expect(($('#add-destination') as HTMLSelectElement).disabled).toBe(true)
    await closeDrawer()
    await save()
    expect(posts(calls, '/api/watchlist')).toMatchObject([{ library_id: null }])
    expect($$('#item-location')).toHaveLength(0)
  })
})

describe('the camera', () => {
  const visible = () => {
    const el = document.querySelector('[data-testid="camera"]')
    return !!el && el.closest<HTMLElement>('section')!.style.display !== 'none'
  }

  it('is on at once on a phone and gives way to the title', async () => {
    phone()
    mockApi({
      ...baseRoutes(false),
      'GET /api/lookup/barcode/:code': lookup({ code: '4902370550733' }),
      'GET /api/catalog/releases': [release()],
      ...saves(),
    })
    await open()
    await vi.waitFor(() => expect(visible()).toBe(true))
    // No keyboard over the camera.
    expect(document.activeElement).not.toBe($('[data-testid="search-input"]'))
    camera.detect!('4902370550733')
    await settle()
    expect(visible()).toBe(false)
    expect(document.activeElement).toBe($('[data-testid="search-input"]'))
    // Whatever it still reads while the title is typed is not meant.
    camera.detect!('0045496420055')
    await settle()
    expect($('[data-testid="scanned"]').textContent).toContain('4902370550733')
    await search('mario')
    click('[data-testid="game-row"]')
    await settle()
    expect(await drafts()).toHaveLength(1)
    expect(visible()).toBe(true)
  })

  it('reads nothing behind a drawer, and Escape closes only that', async () => {
    phone()
    const calls = mockApi({ ...baseRoutes(false), 'GET /api/catalog/releases': [release()] })
    await open()
    await vi.waitFor(() => expect(visible()).toBe(true))
    const escape = async () => {
      document.activeElement!.dispatchEvent(
        new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }),
      )
      await settle()
    }
    await drawer('defaults')
    camera.detect!('4902370550733')
    await settle()
    expect(calls.some((c) => c.path.includes('/barcode/'))).toBe(false)
    await escape()
    expect($$('[data-testid="add-drawer"][data-up="true"]')).toHaveLength(0)
    // From the second page it leads back to the first.
    await search('mario')
    expect(visible()).toBe(false)
    await escape()
    expect($$('[data-testid="page-back"]')).toHaveLength(0)
    expect(useUiStore().addOpen).toBe(true)
    await escape()
    expect(useUiStore().addOpen).toBe(false)
  })

  it('takes a number typed by hand, in any case', async () => {
    phone()
    const calls = mockApi({
      ...baseRoutes(false),
      'GET /api/lookup/barcode/:code': lookup({ code: 'NTR-IPKD-NOE' }),
    })
    await open()
    await tab('code')
    type('[data-testid="search-input"]', 'ntr-ipkd-noe')
    await nextTick()
    expect($$('[data-testid="use-code"]')).toHaveLength(1)
    submit('[data-testid="search-form"]')
    await settle()
    expect(calls.some((c) => c.path === '/api/lookup/barcode/NTR-IPKD-NOE')).toBe(true)
    // Another way of entering is another game.
    click('[data-testid="page-back"]')
    await nextTick()
    await tab('title')
    expect($$('[data-testid="scanned"]')).toHaveLength(0)
  })

  it('is off on a computer until switched on, and stays as it was left', async () => {
    mockApi(baseRoutes())
    await open()
    expect(visible()).toBe(false)
    expect(document.activeElement).toBe($('[data-testid="search-input"]'))
    click('[data-testid="camera-toggle"]')
    await vi.waitFor(() => expect(visible()).toBe(true))
    await tab('code')
    expect(visible()).toBe(true)
    const again = async (...args: [AddMode?, AddDestination?]) => {
      useUiStore().addOpen = false
      await settle()
      useUiStore().openAdd(LIB, ...args)
      await settle()
    }
    await again()
    await vi.waitFor(() => expect(visible()).toBe(true))
    expect($('[data-testid="tab-code"]').dataset.state).toBe('active')
    // What isn't out yet has no box to scan.
    await again('search', 'track')
    expect(visible()).toBe(false)
    expect($('[data-testid="tab-title"]').dataset.state).toBe('active')
    await again()
    click('[data-testid="camera-toggle"]')
    await nextTick()
    expect(visible()).toBe(false)
    await again('scan')
    await vi.waitFor(() => expect(visible()).toBe(true))
    expect(useUiStore().addCamera).toBe(false)
  })

  it('lets the drawers be dragged by their tabs', async () => {
    mockApi(baseRoutes())
    await open()
    // The test page has no layout: a card of 400 px with a tab of 50.
    vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockImplementation(function (
      this: HTMLElement,
    ) {
      return this.tagName === 'BUTTON' ? 50 : 400
    })
    HTMLElement.prototype.setPointerCapture = () => {}
    const tabOf = (name: string) => $(`[data-testid="open-${name}"]`)
    const up = () => $$('[data-testid="add-drawer"][data-up="true"]').length === 1
    let time = 0
    const pointer = (el: Element, type: string, y: number, wait = 500) => {
      const event = new MouseEvent(type, { bubbles: true, clientY: y })
      Object.defineProperty(event, 'timeStamp', { value: (time += wait) })
      el.dispatchEvent(event)
      return nextTick()
    }
    const drag = async (el: HTMLElement, from: number, to: number, wait?: number) => {
      await pointer(el, 'pointerdown', from)
      await pointer(el, 'pointermove', to, wait)
      const { transform } = el.closest('section')!.style
      await pointer(el, 'pointerup', to)
      // Browsers send a click after it.
      el.click()
      await settle()
      return transform
    }
    for (const name of ['defaults', 'list']) {
      // Follows the finger and falls back where it wasn't pulled far.
      expect(await drag(tabOf(name), 700, 600)).toBe('translateY(250px)')
      expect(up()).toBe(false)
      expect(await drag(tabOf(name), 700, 450)).toBe('translateY(100px)')
      expect(up()).toBe(true)
      // A flick is enough; past the end it stops.
      expect(await drag(tabOf(name), 300, 340, 20)).toBe('translateY(40px)')
      expect(up()).toBe(false)
      expect(await drag(tabOf(name), 700, 100)).toBe('translateY(0px)')
      expect(up()).toBe(true)
      tabOf(name).click()
      await settle()
      expect(up()).toBe(false)
    }
    vi.restoreAllMocks()
  })

  it('clears the title without leaving the page', async () => {
    mockApi(baseRoutes())
    await open()
    type('[data-testid="search-input"]', 'NBA 2K24')
    await nextTick()
    click('[data-testid="clear-query"]')
    await nextTick()
    expect(($('[data-testid="search-input"]') as HTMLInputElement).value).toBe('')
    expect($$('[data-testid="page-back"]')).toHaveLength(1)
  })
})

it('is loaded with the app only once opened', async () => {
  const library = makeLibrary({ id: LIB, role: 'owner' })
  mockApi({ ...layoutRoutes(library), ...baseRoutes(), 'GET /api/lists': [] })
  await renderApp('/lists')
  expect($$('[data-testid="add-dialog"]')).toHaveLength(0)
  useUiStore().openAdd(LIB)
  await vi.waitFor(() => expect($$('[data-testid="add-dialog"]')).toHaveLength(1))
})
