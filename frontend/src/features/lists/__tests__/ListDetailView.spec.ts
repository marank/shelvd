import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mockApi, openMenu, pageText, renderComponent, settle, type ApiCall } from '@/test/utils'
import ListDetailView from '../views/ListDetailView.vue'
import { entry, list } from './fixtures'

const toast = vi.hoisted(() => ({
  success: vi.fn<(message: string) => void>(),
  error: vi.fn<(message: string) => void>(),
  info: vi.fn<(message: string) => void>(),
}))
vi.mock('vue-sonner', async (original) => ({ ...(await original<object>()), toast }))

const URL = '/lists/l1'

function body(selector: string): HTMLElement {
  return document.body.querySelector(selector) as HTMLElement
}

function patches(calls: ApiCall[]) {
  return calls.filter((c) => c.method === 'PATCH').map((c) => [c.path.split('/').pop(), c.body])
}

function setup(
  entries = [entry('a', 'Alpha', 1, 'first'), entry('b', 'Beta', 2), entry('c', 'Gamma', 3)],
  extra = {},
) {
  return mockApi({
    'GET /api/lists/l1': list('l1', 'Wishlist', { description: 'Want these', ...extra }),
    'GET /api/lists/l1/entries': entries,
    'PATCH /api/lists/l1/entries/:id': ({ body: b }: ApiCall, { id }: Record<string, string>) => ({
      ...entry(id!, 'x', 1),
      ...(b as object),
    }),
    'DELETE /api/lists/l1/entries/:id': { status: 204 },
    'PATCH /api/lists/l1': ({ body: b }: ApiCall) => ({
      ...list('l1', 'Wishlist'),
      ...(b as object),
    }),
    'DELETE /api/lists/l1': { status: 204 },
    'POST /api/lists/l1/public-link': list('l1', 'Wishlist', { public_token: 'tok123' }),
    'DELETE /api/lists/l1/public-link': list('l1', 'Wishlist'),
  })
}

const rows = () => [...document.body.querySelectorAll<HTMLElement>('[data-testid="item-row"]')]

/** Opens the ⋮ of the nth game and picks something. */
async function pick(index: number, action: string) {
  body(`li:nth-child(${index + 1}) [data-testid="entry-menu"]`).dispatchEvent(
    new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }),
  )
  await settle()
  body(`[data-testid="${action}"]`).click()
  await settle()
}
async function write(text: string) {
  const input = body('[data-testid="entry-note"]') as HTMLInputElement
  input.value = text
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await settle()
  input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
  await settle()
}

describe('ListDetailView', () => {
  beforeEach(() => vi.clearAllMocks())

  it('shows the list and its entries ordered by position', async () => {
    setup([entry('b', 'Beta', 2), entry('a', 'Alpha', 1, 'first')])
    const { wrapper } = await renderComponent(ListDetailView, { url: URL })
    expect(wrapper.find('h1').text()).toContain('Wishlist')
    expect(pageText()).toContain('Want these')
    expect(rows().map((r) => r.textContent)).toEqual([
      expect.stringContaining('Alpha'),
      expect.stringContaining('Beta'),
    ])
    expect(rows()[0]!.textContent).toContain('Switch')
    expect(rows()[0]!.textContent).toContain('2017 · first')
    expect(rows()[0]!.getAttribute('href')).toBe('/releases/r-a')
    expect(wrapper.find('[data-testid="to-lists"]').attributes('href')).toBe('/lists')
  })

  it('sorts and splits up like any other list; places only count in its own order', async () => {
    setup()
    await renderComponent(ListDetailView, { url: URL })
    await openMenu('sort-button')
    body('[data-testid="sort-desc"]').click()
    await settle()
    expect(rows().map((r) => r.dataset.itemId)).toEqual(['c', 'b', 'a'])
    await openMenu('section-picker')
    body('[data-testid="section-platform.name"]').click()
    await settle()
    expect(body('[data-testid="section-header"]').textContent).toContain('Nintendo Switch')
    body('[data-testid="entry-menu"]').dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }),
    )
    await settle()
    expect(body('[data-testid="edit-note"]')).not.toBeNull()
    expect(body('[data-testid="move-up"]')).toBeNull()
  })

  it('shows an empty state', async () => {
    setup([])
    await renderComponent(ListDetailView, { url: URL })
    expect(pageText()).toContain('This list is empty')
  })

  it('shows a not-found page for unknown lists', async () => {
    mockApi({ 'GET /api/lists/l1/entries': [] })
    await renderComponent(ListDetailView, { url: URL })
    expect(pageText()).toContain("This list doesn't exist (anymore).")
  })

  it('links to the edit page', async () => {
    setup()
    const { wrapper } = await renderComponent(ListDetailView, { url: URL })
    expect(wrapper.find('[data-testid="edit-list"]').attributes('href')).toBe('/lists/l1/edit')
    expect(document.body.querySelector('[role="dialog"]')).toBeNull()
  })

  it('saves a changed note and skips an unchanged one', async () => {
    const calls = setup()
    await renderComponent(ListDetailView, { url: URL })
    await pick(0, 'edit-note')
    expect((body('[data-testid="entry-note"]') as HTMLInputElement).value).toBe('first')
    await write(' first ')
    expect(patches(calls)).toEqual([])
    await vi.waitFor(() => expect(body('[data-testid="entry-note"]')).toBeNull())
    await pick(0, 'edit-note')
    await write(' great game ')
    await vi.waitFor(() => expect(toast.success).toHaveBeenCalledWith('Note saved.'))
    expect(patches(calls)).toEqual([['a', { note: 'great game' }]])
  })

  it('reports a failed note update and keeps what was written', async () => {
    mockApi({
      'GET /api/lists/l1': list('l1', 'Wishlist'),
      'GET /api/lists/l1/entries': [entry('a', 'Alpha', 1)],
      'PATCH /api/lists/l1/entries/:id': { status: 400, body: { detail: 'Bad note' } },
    })
    await renderComponent(ListDetailView, { url: URL })
    await pick(0, 'edit-note')
    await write('x')
    await vi.waitFor(() => expect(toast.error).toHaveBeenCalledWith('Bad note'))
    expect((body('[data-testid="entry-note"]') as HTMLInputElement).value).toBe('x')
  })

  it('moves entries by swapping positions with the neighbour', async () => {
    const calls = setup()
    await renderComponent(ListDetailView, { url: URL })
    await pick(0, 'move-down')
    await vi.waitFor(() =>
      expect(patches(calls)).toEqual([
        ['a', { position: 2 }],
        ['b', { position: 1 }],
      ]),
    )
    // The menu stays for the next step; the first can't go up.
    expect(body('[data-testid="move-up"]').hasAttribute('data-disabled')).toBe(true)
  })

  it('removes an entry', async () => {
    const calls = setup()
    await renderComponent(ListDetailView, { url: URL })
    await pick(1, 'remove-entry')
    await vi.waitFor(() => expect(toast.success).toHaveBeenCalledWith('Removed from the list.'))
    expect(calls.some((c) => c.method === 'DELETE' && c.path === '/api/lists/l1/entries/b')).toBe(
      true,
    )
  })

  it('creates, copies and turns off the public link', async () => {
    let token: string | null = null
    const calls = mockApi({
      'GET /api/lists/l1': () => list('l1', 'Wishlist', { public_token: token }),
      'GET /api/lists/l1/entries': [],
      'POST /api/lists/l1/public-link': () => (
        (token = 'tok123'),
        list('l1', 'W', { public_token: token })
      ),
      'DELETE /api/lists/l1/public-link': () => ((token = null), list('l1', 'W')),
    })
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValue(undefined)
    vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText } })
    await renderComponent(ListDetailView, { url: URL })
    body('[data-testid="share-list"]').click()
    await settle()
    expect(pageText()).toContain('Only you can see this list.')
    body('[data-testid="enable-link"]').click()
    await vi.waitFor(() => expect(body('[data-testid="link-url"]')).not.toBeNull())
    const url = `${window.location.origin}/share/list/tok123`
    expect((body('[data-testid="link-url"]') as HTMLInputElement).value).toBe(url)
    expect(body('a[target="_blank"]').getAttribute('href')).toBe(url)
    expect(toast.success).toHaveBeenCalledWith('Public link created.')
    body('[data-testid="link-url"]').dispatchEvent(new Event('focus'))

    body('[data-testid="copy-link"]').click()
    await vi.waitFor(() => expect(toast.success).toHaveBeenCalledWith('Link copied.'))
    expect(writeText).toHaveBeenCalledWith(url)

    writeText.mockRejectedValueOnce(new Error('denied'))
    body('[data-testid="copy-link"]').click()
    await vi.waitFor(() => expect(toast.error).toHaveBeenCalledWith("Couldn't copy the link."))

    body('[data-testid="disable-link"]').click()
    await vi.waitFor(() => expect(body('[data-testid="enable-link"]')).not.toBeNull())
    expect(toast.success).toHaveBeenCalledWith('Public link turned off.')
    expect(calls.filter((c) => c.path.endsWith('public-link')).map((c) => c.method)).toEqual([
      'POST',
      'DELETE',
    ])
  })

  it('reports a failed public link toggle', async () => {
    mockApi({
      'GET /api/lists/l1': list('l1', 'Wishlist'),
      'GET /api/lists/l1/entries': [],
      'POST /api/lists/l1/public-link': { status: 500, body: { detail: 'No link' } },
    })
    await renderComponent(ListDetailView, { url: URL })
    body('[data-testid="share-list"]').click()
    await settle()
    body('[data-testid="enable-link"]').click()
    await vi.waitFor(() => expect(toast.error).toHaveBeenCalledWith('No link'))
  })
})
