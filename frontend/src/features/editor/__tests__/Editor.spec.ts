import { describe, expect, it, vi } from 'vitest'
import { api } from '@/api/client'
import type { Item } from '@/api/types'
import { i18n } from '@/i18n'
import { backTarget, splitList } from '@/features/works/composables/form'
import { layoutRoutes, makeItem, makeLibrary, makeRelease, makeWork } from '@/test/fixtures'
import {
  mockApi,
  pageText,
  pickerChips as chips,
  pickTerm,
  plainUser,
  renderApp,
  settle,
  type ApiCall,
} from '@/test/utils'
import { EDITOR_FIELDS, GAME_MODES, LANGUAGES, PERSPECTIVES } from '../fields'

const release = makeRelease({ id: 'rel-1', work_id: 'work-1', edition: 'Booster' })
const german = makeRelease({ id: 'rel-2', work_id: 'work-1', region: 'de' })
const place = { id: 'loc-1', name: 'Box', path: 'Office › Box', trail: [] }
const item = makeItem({
  id: 'item-1',
  release,
  title: 'My MK8',
  title_override: 'My MK8',
  has_cover_override: true,
  purchase_price: '49.90',
  location: place,
})

function routes(extra: Record<string, unknown> = {}, items: Item[] = [item], role = 'owner') {
  return {
    ...layoutRoutes(makeLibrary({ role: role })),
    'GET /api/libraries/lib-1/tree': { total: 0, group_by: [], nodes: [] },
    'GET /api/catalog/works/work-1': makeWork({ releases: [release, german] }),
    'GET /api/catalog/releases/rel-1': release,
    'GET /api/items/item-1': items[0],
    'GET /api/libraries/lib-1/items/item-1': items[0],
    'GET /api/libraries/lib-1/items': { count: items.length, items },
    'GET /api/libraries/lib-1/locations': [],
    'GET /api/libraries/lib-1/people': [],
    'GET /api/watchlist': [],
    'PATCH /api/editor/work-1': { status: 204 },
    ...extra,
  }
}
/** The catalog as somebody sees it who may not change it. */
function readOnly(extra: Record<string, unknown> = {}, items: Item[] = [item]) {
  const locked = { ...release, can_edit: false }
  return routes(
    {
      'GET /api/catalog/works/work-1': makeWork({ can_edit: false, releases: [locked] }),
      ...extra,
    },
    items.map((i) => ({ ...i, release: locked })),
  )
}

const $ = <E extends HTMLElement = HTMLElement>(selector: string) =>
  document.querySelector<E>(selector)
const q = (id: string) => $(`[data-testid="${id}"]`)
async function shown(id: string) {
  await vi.waitFor(() => expect(q(id)).not.toBeNull())
  return q(id)!
}
async function click(id: string) {
  ;(await shown(id)).click()
  await settle()
}
async function type(selector: string, value: string) {
  const input = $<HTMLInputElement>(selector)!
  input.value = value
  input.dispatchEvent(new Event('input'))
  await settle()
}
async function key(selector: string, name: string) {
  $(selector)!.dispatchEvent(
    new KeyboardEvent('keydown', { key: name, bubbles: true, cancelable: true }),
  )
  await settle()
}
async function submit() {
  $('form')!.dispatchEvent(new Event('submit'))
  await settle()
}
const saved = (calls: ApiCall[]) => calls.find((c) => c.path === '/api/editor/work-1')?.body

describe('the editor', () => {
  it('helpers', () => {
    expect(splitList(' a, b ,,')).toEqual(['a', 'b'])
    expect(backTarget('/l/x')).toBe('/l/x')
    expect(backTarget('//evil.example')).toEqual({ name: 'home' })
    expect(backTarget(undefined)).toEqual({ name: 'home' })
  })

  it('explains every field in both languages and knows IGDB’s values', () => {
    const slug = (v: string) =>
      v
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '_')
        .replace(/^_|_$/g, '')
    const keys = [
      ...EDITOR_FIELDS.map((f) => `editor.hints.${f.level}.${f.name}`),
      ...GAME_MODES.map((v) => `choices.game_mode.${slug(v)}`),
      ...PERSPECTIVES.map((v) => `choices.perspective.${slug(v)}`),
      ...LANGUAGES.map((v) => `choices.language.${slug(v)}`),
    ]
    for (const locale of ['de', 'en'] as const)
      expect(keys.filter((k) => !i18n.global.te(k, locale))).toEqual([])
  })

  it('takes the old addresses into the game’s editor', async () => {
    mockApi(routes())
    const { router } = await renderApp('/works/work-1/edit?back=/x')
    const at = () => router.currentRoute.value.fullPath
    expect(at()).toBe('/edit/work-1?back=/x')
    await router.push('/releases/rel-1/edit')
    await vi.waitFor(() => expect(at()).toBe('/edit/work-1?release=rel-1'))
    await router.push('/items/item-1/edit?back=/x')
    await vi.waitFor(() => expect(at()).toBe('/edit/work-1?item=item-1&back=/x'))
    // An entry that is gone says so.
    await router.push('/releases/none/edit')
    await vi.waitFor(() => expect(pageText()).toContain('doesn’t exist'))
    await router.push('/edit/none')
    await shown('editor-gone')
  })

  it('opens the level one came for and saves all of them in one go', async () => {
    const calls = mockApi(
      routes({
        'GET /api/catalog/genres': [{ id: 'genre-party', name: 'Party', uses: 3 }],
        'GET /api/catalog/companies': [],
        'GET /api/catalog/editions': [],
      }),
    )
    const { router } = await renderApp('/edit/work-1?item=item-1')
    await shown('editor-item')
    // The copy is open, what applies to everybody is folded in.
    expect($('#item-title')).not.toBeNull()
    expect([$('#work-title'), $('#release-edition')]).toEqual([null, null])
    expect(q('reach-item')!.textContent).toContain('Meine Spiele')
    expect(q('reach-work')!.textContent).toContain('all 2 releases')
    expect((q('edit-save') as HTMLButtonElement).disabled).toBe(true)

    await type('#item-notes', 'Mint')
    await type('#item-purchase_price', '')
    await type('#item-tags', 'Steelbook, signed ,')
    await click('original-title')

    await click('toggle-release')
    await type('#release-players_offline', '4')
    await type('#release-edition', 'Deluxe')
    $('[aria-label="Remove Nintendo"]')!.click()
    ;(await shown('precision-tba')).click()
    await type('#release-barcodes', '4006381 333931')
    await key('#release-barcodes', 'Enter')

    await click('toggle-work')
    await pickTerm('#work-genres', 'Par', 'Party')
    expect(chips('#work-genres')).toEqual(['Racing', 'Party'])
    $('[data-edit="work.game_modes"] [data-value="Co-operative"]')!.click()
    const add = q('add-language') as HTMLSelectElement
    for (const language of ['German', 'French']) {
      add.value = language
      add.dispatchEvent(new Event('change'))
      await settle()
    }
    $('[data-language="German"] [data-kind="audio"]')!.click()
    await settle()
    await type('[data-testid="play-time-main"]', '12.5')

    const summary = q('editor-changes')!.textContent
    expect(summary).toContain('Release Switch · PAL / Europe · Booster:')
    expect(summary).toContain('Copy Switch · PAL / Europe · Booster · Box:')
    await submit()
    // Only what was changed; a language with nothing ticked is none.
    expect(saved(calls)).toEqual({
      work: {
        genres: [{ id: 'genre-racing' }, { id: 'genre-party' }],
        game_modes: ['Co-operative'],
        languages: { German: ['audio'] },
        play_times: { main: 12.5, extra: null, complete: null },
      },
      releases: [
        {
          id: 'rel-1',
          players_offline: 4,
          edition: 'Deluxe',
          publisher: null,
          release_precision: 'tba',
          release_date: null,
          release_date_end: null,
          barcodes: ['0045496420253', '4006381333931'],
        },
      ],
      items: [
        {
          id: 'item-1',
          notes: 'Mint',
          purchase_price: null,
          tags: ['Steelbook', 'signed'],
          title_override: '',
        },
      ],
    })
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/items/item-1'))
  })

  it('shows which title and cover apply', async () => {
    mockApi(routes())
    await renderApp('/edit/work-1?item=item-1')
    await shown('value-chain')
    const applies = (level: string, of: string) =>
      $(`[data-testid="chain-${level}"] [data-testid="chain-${of}"]`)!.dataset.applies === 'true'
    expect(applies('item', 'title')).toBe(true)
    await click('original-title')
    expect([applies('item', 'title'), applies('work', 'title')]).toEqual([false, true])
    // From there to the field: its level opens, the field says what it is for.
    $('[data-testid="chain-release"] [data-testid="chain-title"]')!.click()
    await settle()
    expect(document.activeElement?.id).toBe('release-title')
  })

  it('finds where something is changed', async () => {
    mockApi(routes())
    const { router } = await renderApp('/edit/work-1')
    await shown('field-finder')
    $('[data-testid="field-finder"]')!.dispatchEvent(new Event('focus'))
    await type('[data-testid="field-finder"]', 'nonsense')
    expect(pageText()).toContain('No matching field')
    await type('[data-testid="field-finder"]', 'pegi')
    expect($('[role="option"]')!.textContent).toContain('Release › Age rating')
    await key('[data-testid="field-finder"]', 'Enter')
    expect(router.currentRoute.value.query.release).toBe('rel-1')
    expect(document.activeElement?.id).toBe('release-age_rating')
    // A copy's field leads to the copy.
    await type('[data-testid="field-finder"]', 'shelf')
    ;(await shown('find-item-location_id')).dispatchEvent(new MouseEvent('mousedown'))
    await vi.waitFor(() => expect(router.currentRoute.value.query.item).toBe('item-1'))
  })

  it('keeps changes on another branch, takes them back and asks before leaving', async () => {
    const calls = mockApi(routes())
    const { router } = await renderApp('/edit/work-1?release=rel-1')
    await shown('editor-release')
    await type('#release-edition', 'A')
    await click('tree-rel-2')
    expect($<HTMLInputElement>('#release-edition')!.value).toBe('')
    await type('#release-edition', 'B')
    await click('undo-release-edition')
    await click('tree-rel-1')
    expect($<HTMLInputElement>('#release-edition')!.value).toBe('A')
    // Typed back to what it was: no change – nor is a blank at the end, which stays typed.
    await type('#release-edition', 'Booster ')
    expect(q('editor-changes')).toBeNull()
    expect($<HTMLInputElement>('#release-edition')!.value).toBe('Booster ')

    await type('#release-edition', 'A')
    await router.push('/wishlist')
    await shown('confirm-dialog')
    expect(router.currentRoute.value.name).toBe('editor')
    await click('confirm-button')
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/wishlist'))
    expect(saved(calls)).toBeUndefined()
  })

  it('stays open with the error when saving fails', async () => {
    mockApi(
      routes({
        'PATCH /api/editor/work-1': { status: 400, body: { detail: 'A title is required.' } },
      }),
    )
    const { router } = await renderApp('/edit/work-1')
    await shown('editor-work')
    await type('#work-title', '')
    await submit()
    await vi.waitFor(() => expect(q('edit-error')?.textContent).toBe('A title is required.'))
    expect(router.currentRoute.value.name).toBe('editor')
    await click('editor-discard')
    expect($<HTMLInputElement>('#work-title')!.value).toBe('Mario Kart 8 Deluxe')
  })

  it.each([
    ['work', '/api/catalog/works/{work_id}/cover', '/api/catalog/works/work-1/cover'],
    ['release', '/api/catalog/releases/{release_id}/cover', '/api/catalog/releases/rel-1/cover'],
    [
      'item',
      '/api/libraries/{library_id}/items/{item_id}/cover',
      '/api/libraries/lib-1/items/item-1/cover',
    ],
  ])('stores and removes the cover of the %s at once', async (level, path, url) => {
    const own = { ...release, cover_url: '/media/r.png' }
    const calls = mockApi(
      routes({
        'GET /api/catalog/works/work-1': makeWork({
          has_cover: true,
          cover_url: '/media/w.png',
          releases: [own],
        }),
        [`DELETE ${url}`]: {},
      }),
    )
    const query = { work: '', release: '?release=rel-1', item: '?item=item-1' }[level]
    await renderApp(`/edit/work-1${query}`)
    const input = (await shown(`cover-input-${level}`)) as HTMLInputElement
    const post = vi.spyOn(api, 'POST')
    const file = new File(['x'], 'c.png')
    Object.defineProperty(input, 'files', { value: [file], configurable: true })
    post.mockResolvedValueOnce({
      data: undefined,
      error: { detail: 'Not an image.' },
      response: new Response('{}', { status: 400 }),
    })
    input.dispatchEvent(new Event('change'))
    await vi.waitFor(() => expect(pageText()).toContain('Not an image.'))
    expect(post.mock.calls[0]![0]).toBe(path)
    post.mockRestore()
    await click(`cover-remove-${level}`)
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'DELETE')).toBe(true))
  })
})

describe('the editor for people who only keep copies', () => {
  it('edits the copy and shows the catalog’s values without the levels', async () => {
    const calls = mockApi(readOnly())
    await renderApp('/edit/work-1?item=item-1', { user: plainUser })
    await shown('editor-catalog')
    for (const id of [
      'editor-work',
      'editor-release',
      'value-chain',
      'field-finder',
      'new-release',
    ])
      expect(q(id)).toBeNull()
    // One copy: nothing to choose from.
    expect(q('editor-tree')).toBeNull()
    expect(q('editor-catalog')!.textContent).toContain('Booster')
    expect(q('other-release')!.getAttribute('href')).toBe('/items/item-1/release')
    await click('original-title')
    await submit()
    expect(saved(calls)).toEqual({
      work: null,
      releases: [],
      items: [{ id: 'item-1', title_override: '' }],
    })
  })

  it('keeps a description per language and the trailers', async () => {
    const [known, own] = ['aaaaaaaaaa1', 'bbbbbbbbbb2']
    const video = { id: 'v-1', youtube_id: known, name: 'Launch', source: 'igdb', hidden: false }
    const calls = mockApi(
      routes({
        'GET /api/catalog/works/work-1': makeWork({ releases: [release], videos: [video] }),
      }),
    )
    await renderApp('/edit/work-1')
    await shown('editor-work')
    if (!$('#work-title')) await click('toggle-work')
    expect($<HTMLTextAreaElement>('#work-summary-en')!.value).toBe('Karts.')
    await type('#work-summary-de', ' Autos. ')

    await type('#work-videos', 'https://example.org/clip')
    await click('video-add')
    expect($('[data-edit="work.videos"] [role="alert"]')!.textContent).toContain('YouTube')
    await type('#work-videos', `https://youtu.be/${known}`)
    await key('#work-videos', 'Enter')
    expect($('[data-edit="work.videos"] [role="alert"]')!.textContent).toContain('already')
    await type('#work-videos', `https://youtu.be/${own}`)
    await click('video-add')
    await type(`[data-testid="edit-video-${own}"] input`, 'Mine')
    await click('video-hide')
    await submit()
    expect(saved(calls)).toMatchObject({
      work: {
        summaries: { de: 'Autos.', en: 'Karts.' },
        videos: [
          { youtube_id: known, name: 'Launch', hidden: true },
          { youtube_id: own, name: 'Mine', hidden: false },
        ],
      },
    })
  })

  it('removes a trailer of one’s own', async () => {
    const own = { id: 'v-1', youtube_id: 'aaaaaaaaaa1', name: '', source: 'manual', hidden: false }
    const calls = mockApi(
      routes({ 'GET /api/catalog/works/work-1': makeWork({ releases: [release], videos: [own] }) }),
    )
    await renderApp('/edit/work-1')
    await shown('editor-work')
    if (!$('#work-title')) await click('toggle-work')
    await click('video-remove')
    await submit()
    expect(saved(calls)).toMatchObject({ work: { videos: [] } })
  })

  it('offers their copies when there are several', async () => {
    mockApi(readOnly({}, [item, makeItem({ id: 'item-2', status: 'sold' })]))
    await renderApp('/edit/work-1', { user: plainUser })
    await shown('tree-item-2')
    expect(q('tree-item-1')!.getAttribute('aria-current')).toBe('true')
    expect(q('tree-work')).toBeNull()
    // Told apart by number, place and what became of them; the release is only a heading.
    expect(q('tree-item-1')!.textContent).toContain('Copy 1 · Box')
    expect(q('tree-item-2')!.textContent).toMatch(/Copy 2.*Sold/)
    expect(q('tree-rel-1')!.tagName).toBe('DIV')
  })

  it('is closed for viewers and without a copy', async () => {
    mockApi({ ...readOnly(), ...layoutRoutes(makeLibrary({ role: 'viewer' })) })
    const { router } = await renderApp('/edit/work-1?item=item-1', { user: plainUser })
    await shown('forbidden')
    mockApi(readOnly({}, []))
    await router.push('/')
    await renderApp('/edit/work-1', { user: plainUser })
    expect(await shown('forbidden')).not.toBeNull()
  })

  it('locks the game for whoever may only correct their own release', async () => {
    mockApi(
      routes({
        'GET /api/catalog/works/work-1': makeWork({ can_edit: false, releases: [release] }),
      }),
    )
    await renderApp('/edit/work-1?release=rel-1', { user: plainUser })
    await shown('editor-release')
    await click('toggle-work')
    expect($('#work-title')).toBeNull()
    expect(q('editor-work')!.textContent).toContain('Racing')
    expect(q('merge-work')).toBeNull()
  })
})
