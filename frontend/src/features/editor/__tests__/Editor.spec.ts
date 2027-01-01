import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Item, Release } from '@/api/types'
import { i18n } from '@/i18n'
import { backTarget, splitList } from '@/features/works/composables/form'
import { layoutRoutes, makeItem, makeLibrary, makeRelease, makeWork } from '@/test/fixtures'
import {
  mockApi,
  pageText,
  pickerChips as chips,
  pickOption,
  pickTerm,
  plainUser,
  renderApp,
  settle,
  type ApiCall,
} from '@/test/utils'
import { EDITOR_FIELDS, GAME_MODES, GROUPS, LANGUAGES, PERSPECTIVES } from '../fields'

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
    'GET /api/catalog/platforms': [release.platform],
    'GET /api/play': [],
    'GET /api/play/ratings/work-1': { rating: null },
    'PATCH /api/editor/work-1': { added: [], added_items: [] },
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
/** Saved, it leads to the page of what was opened, which is loaded only then. */
const left = () => vi.waitFor(() => expect(q('editor')).toBeNull())
/** With room (a desktop) every group lies open, on a phone they are folded in. */
const screen = (wide: boolean) =>
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: wide && query.includes('min-width: 1024px'),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
beforeEach(() => screen(true))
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
      // A platform is called and explained by what the game is.
      ...EDITOR_FIELDS.filter((f) => f.name !== 'platform_id').map(
        (f) => `editor.hints.${f.level}.${f.name}`,
      ),
      ...['game', 'video', 'toy'].flatMap((kind) =>
        ['label', 'hint', 'choose', 'none'].map((word) => `editor.platform.${kind}.${word}`),
      ),
      ...Object.entries(GROUPS).flatMap(([level, groups]) =>
        Object.keys(groups).map((group) => `editor.groups.${level}.${group}`),
      ),
      ...GAME_MODES.map((v) => `choices.game_mode.${slug(v)}`),
      ...PERSPECTIVES.map((v) => `choices.perspective.${slug(v)}`),
      ...LANGUAGES.map((v) => `choices.language.${slug(v)}`),
    ]
    for (const locale of ['de', 'en'] as const)
      expect(keys.filter((k) => !i18n.global.te(k, locale))).toEqual([])
  })

  it('has every field in one group', () => {
    const grouped = Object.entries(GROUPS).flatMap(([level, groups]) =>
      Object.values(groups).flatMap((names) => names.map((name) => `${level}.${name}`)),
    )
    expect(grouped.sort()).toEqual(EDITOR_FIELDS.map((f) => `${f.level}.${f.name}`).sort())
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

  it('leads back as a step in the history where it can', async () => {
    mockApi(routes())
    const { router } = await renderApp('/edit/work-1?item=item-1&back=/lists')
    await shown('edit-back')
    const back = vi.spyOn(router, 'back').mockImplementation(() => {})
    const { history } = router.options
    const state = vi.spyOn(history, 'state', 'get').mockReturnValue({ back: '/lists' })
    await click('edit-back')
    expect(back).toHaveBeenCalledOnce()
    // Come here from elsewhere: to the page named.
    state.mockReturnValue({ back: '/works/work-1' })
    await click('edit-back')
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/lists'))
    expect(back).toHaveBeenCalledOnce()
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
    // The copy is what one sees, what applies to everybody is above it in the tree.
    expect($('#item-title')).not.toBeNull()
    expect([$('#work-title'), $('#release-edition')]).toEqual([null, null])
    expect(q('reach-item')!.textContent).toContain('Meine Spiele')
    expect(q('tree-item-1')!.getAttribute('aria-current')).toBe('true')
    expect((q('edit-save') as HTMLButtonElement).disabled).toBe(true)

    await type('#item-notes', 'Mint')
    await type('#item-purchase_price', '')
    await type('#item-tags', 'Steelbook, signed ,')
    await click('original-title')

    await click('tree-rel-1')
    expect(q('editor-item')).toBeNull()
    expect(router.currentRoute.value.fullPath).toBe('/edit/work-1?item=item-1&level=release')
    await type('#release-players_offline', '4')
    await type('#release-edition', 'Deluxe')
    $('[aria-label="Remove Nintendo"]')!.click()
    await pickOption('date-precision', 'TBA')
    await type('#release-barcodes', '4006381 333931')
    await key('#release-barcodes', 'Enter')

    await click('tree-work-1')
    expect(q('reach-work')!.textContent).toContain('all collections')
    await pickOption('date-precision', 'Year')
    await pickOption('date-year', '2027')
    await pickTerm('#work-genres', 'Par', 'Party')
    expect(chips('#work-genres')).toEqual(['Racing', 'Party'])
    await pickTerm('#work-game_modes', 'Co', 'Co-op')
    await pickOption('add-language', 'German')
    await pickOption('add-language', 'French')
    $('[data-language="de"] [data-kind="audio"]')!.click()
    await settle()
    await type('[data-testid="play-time-main"]', '12.5')

    const summary = q('editor-changes')!.textContent
    expect(summary).toContain('Release Switch · PAL / Europe · Booster:')
    expect(summary).toContain('Copy Switch · PAL / Europe · Booster · Box:')
    await submit()
    // Only what was changed; a language with nothing ticked is none.
    expect(saved(calls)).toEqual({
      work: {
        first_release_precision: 'year',
        first_release_date: '2027-05-01',
        genres: [{ id: 'genre-racing' }, { id: 'genre-party' }],
        game_modes: ['coop'],
        languages: { de: ['audio'] },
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
      new_releases: [],
      new_items: [],
      own: null,
    })
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/items/item-1'))
  })

  it('says at the field which title and cover are shown instead', async () => {
    mockApi(routes())
    await renderApp('/edit/work-1?item=item-1&level=release')
    await shown('editor-release')
    // Nothing of its own: the game's title, as the placeholder.
    expect(q('inherited-release-title')!.title).toBe('Taken from the game')
    expect($<HTMLInputElement>('#release-title')!.placeholder).toBe('Mario Kart 8 Deluxe')
    // From there to the cover that counts.
    await click('cover-below-release')
    await shown('editor-item')
    expect(q('cover-own-item')!.textContent).toBe('A cover of its own')

    expect(q('replaced-item-title')!.title).toBe('Replaces the game’s value')
    await click('original-title')
    expect(q('inherited-item-title')!.title).toBe('Taken from the game')
    await click('tree-rel-1')
    await type('#release-title', 'MK8 DX')
    expect(q('replaced-release-title')).not.toBeNull()
    await click('tree-item-1')
    expect(q('inherited-item-title')!.title).toBe('Taken from the release')
    expect($<HTMLInputElement>('#item-title')!.placeholder).toBe('MK8 DX')
    // The game takes nothing from anywhere.
    await click('tree-work-1')
    expect(q('inherited-work-title')).toBeNull()
    expect(q('cover-below-work')).toBeNull()
  })

  it('folds the groups in on a phone and says what is in them', async () => {
    screen(false)
    mockApi(routes({ 'GET /api/libraries/lib-1/locations': [place] }))
    await renderApp('/edit/work-1?item=item-1')
    await shown('editor-item')
    const summary = (group: string) => q(`summary-${group}`)!.textContent
    // Only the basics lie open.
    const open = [...document.querySelectorAll<HTMLElement>('[data-edit]')]
    expect(open.map((field) => field.dataset.edit)).toEqual([
      'item.title',
      'item.format',
      'item.status',
    ])
    await click('group-item-basics')
    await vi.waitFor(() => expect(summary('item-place')).toContain('Office › Box'))
    expect(summary('item-basics')).toContain('My MK8')
    expect(summary('item-purchase')).toContain('49.90')
    expect(summary('item-notes')).toBe('Nothing entered')

    await click('group-item-notes')
    await type('#item-notes', 'Mint')
    await click('group-item-notes')
    expect($('#item-notes')).toBeNull()
    expect(summary('item-notes')).toBe('Mint')
    await click('changes-toggle')
    expect(q('changes-toggle')!.textContent).toContain('1 change')

    await click('tree-rel-1')
    expect(summary('release-basics')).toContain('Booster')
    // The tree is behind the line that says where one is.
    const toggle = q('tree-toggle')!
    expect(toggle.textContent).toMatch(/Game › Switch$/)
    toggle.click()
    await settle()
    expect(toggle.getAttribute('aria-expanded')).toBe('true')
    await click('tree-rel-2')
    expect(toggle.getAttribute('aria-expanded')).toBe('false')
    await vi.waitFor(() => expect(summary('release-basics')).not.toContain('Booster'))
    await click('tree-work-1')
    expect(summary('work-series')).not.toBe('')

    // The search opens the group its field is in.
    await click('open-finder')
    await type('[data-testid="field-finder"]', 'pegi')
    await key('[data-testid="field-finder"]', 'Enter')
    expect(document.activeElement?.id).toBe('release-age_rating')
    expect(q('open-finder')).not.toBeNull()
  })

  it('folds the branches of the tree', async () => {
    mockApi(routes())
    await renderApp('/edit/work-1?release=rel-2')
    await shown('tree-item-1')
    expect(q('fold-rel-2')).toBeNull() // no copy of it here
    await click('fold-rel-1')
    expect(q('tree-item-1')).toBeNull()
    // What the search leads to unfolds its branch.
    await type('[data-testid="field-finder"]', 'shelf')
    ;(await shown('find-item-location_id')).dispatchEvent(new MouseEvent('mousedown'))
    await vi.waitFor(() => expect(q('tree-item-1')).not.toBeNull())
    await click('fold-work-1')
    expect(q('tree-rel-1')).toBeNull()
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
    const calls = mockApi(
      routes({
        'PATCH /api/editor/work-1': { status: 400, body: { detail: 'A title is required.' } },
      }),
    )
    const { router } = await renderApp('/edit/work-1')
    await shown('editor-work')
    // Nothing is sent without what has to be there: the field is shown instead.
    await type('#work-title', '')
    await click('tree-rel-1')
    await submit()
    await vi.waitFor(() => expect(document.activeElement?.id).toBe('work-title'))
    expect(saved(calls)).toBeUndefined()
    await type('#work-title', 'MK8')
    await submit()
    await vi.waitFor(() => expect(q('edit-error')?.textContent).toBe('A title is required.'))
    expect(router.currentRoute.value.name).toBe('editor')
    await click('editor-discard')
    expect($<HTMLInputElement>('#work-title')!.value).toBe('Mario Kart 8 Deluxe')
  })

  /** The cover the editor shows, and a file chosen for it. */
  const cover = () => $<HTMLImageElement>('[data-edit$=".cover"] img')?.getAttribute('src')
  async function choose(level: string, name = 'c.png') {
    const input = (await shown(`cover-input-${level}`)) as HTMLInputElement
    const file = new File(['x'], name, { type: 'image/png' })
    Object.defineProperty(input, 'files', { value: [file], configurable: true })
    input.dispatchEvent(new Event('change'))
    await settle()
  }
  const changing = (calls: ApiCall[]) =>
    calls.filter((c) => c.method !== 'GET' && c.path !== '/api/catalog/cover-load')
  const covered = () =>
    makeWork({
      has_cover: true,
      cover_url: '/media/w.png',
      releases: [{ ...release, cover_url: '/media/r.png' }, german],
    })

  it.each(['work', 'release', 'item'])(
    'keeps a new or removed cover of the %s until it is saved',
    async (level) => {
      const calls = mockApi(
        routes({
          'GET /api/catalog/works/work-1': covered(),
          'POST /api/editor/work-1': { added: [], added_items: [] },
        }),
      )
      const query = { work: '', release: '?release=rel-1', item: '?item=item-1' }[level]
      await renderApp(`/edit/work-1${query}`)
      await shown(`cover-input-${level}`)
      const before = cover()
      await choose(level)
      expect(cover()).toMatch(/^blob:/)
      expect(q('editor-changes')!.textContent).toContain('Cover')
      await click(`undo-${level}-cover`)
      expect(cover()).toBe(before)
      await click(`cover-remove-${level}`)
      expect(q(`cover-remove-${level}`)).toBeNull()
      // What the level above has comes back; the game has its release's.
      expect(cover()).toBe(
        { work: '/media/r.png', release: '/media/w.png', item: '/media/r.png' }[level],
      )
      await click('editor-discard')
      expect(cover()).toBe(before)
      await choose(level)
      expect(changing(calls)).toEqual([])

      await submit()
      await left()
      const sent = changing(calls)[0]!
      expect([sent.method, sent.path]).toEqual(['POST', '/api/editor/work-1'])
      const id = { work: 'work-1', release: 'rel-1', item: 'item-1' }[level]
      expect(sent.body).toContain(`"cover":{"upload":"${id}"}`)
      expect(sent.body).toContain(`filename="${id}"`)
    },
  )

  it('says what a game is to others, whose cover it shows and how it is sorted', async () => {
    const covered = (r: Release) => ({ ...r, cover_url: `/${r.id}.jpg`, cover_from_game: false })
    const calls = mockApi(
      routes({
        'GET /api/catalog/works/work-1': makeWork({
          releases: [covered(release), covered(german)],
        }),
        'GET /api/catalog/works': [
          {
            id: 'work-0',
            title: 'Mario Kart 8',
            platforms: ['Wii U'],
            releases: 1,
            cover_url: null,
          },
        ],
      }),
    )
    await renderApp('/edit/work-1')
    await shown('editor-work')
    await pickTerm('#work-based_on_id', 'Mario', 'Mario Kart 8 · Wii U')
    await pickTerm('#work-part_ids', 'Mario', 'Mario Kart 8 · Wii U')
    expect(chips('#work-part_ids')).toEqual(['Mario Kart 8'])
    await type('#work-sort_title', ' Mario Kart 08 ')
    await submit()
    expect(saved(calls)).toMatchObject({
      work: {
        based_on_id: 'work-0',
        part_ids: ['work-0'],
        sort_title: 'Mario Kart 08',
      },
    })
  })

  it('keeps when a copy was worth what, and its sale', async () => {
    const calls = mockApi(routes())
    await renderApp('/edit/work-1?item=item-1')
    await shown('editor-item')
    await type('#item-valued_on', '2026-02-03')
    await type('#item-sold_on', '2026-03-04')
    await type('#item-sold_price', '12.5')
    await submit()
    expect(saved(calls)).toMatchObject({
      items: [{ id: 'item-1', valued_on: '2026-02-03', sold_on: '2026-03-04', sold_price: '12.5' }],
    })
  })

  it('removes covers with everything else, and shows a level’s new cover below it', async () => {
    const calls = mockApi(routes({ 'GET /api/catalog/works/work-1': covered() }))
    await renderApp('/edit/work-1')
    await choose('work')
    const chosen = cover()
    await click('tree-rel-2')
    expect(cover()).toBe(chosen)
    await click('tree-rel-1')
    await click('cover-remove-release')
    expect(cover()).toBe(chosen)
    await click('undo-release-cover')
    await click('tree-work-1')
    // The one just chosen and the stored one: both go.
    await click('cover-remove-work')
    await submit()
    await left()
    expect(saved(calls)).toMatchObject({ work: { cover: null }, releases: [] })
  })

  it('takes a found cover and a picture’s address along, for a new copy too', async () => {
    const calls = mockApi(
      routes({
        'GET /api/lookup/providers': [
          { name: 'igdb', label: 'IGDB', kind: 'metadata', enabled: true, covers: true },
        ],
        'GET /api/catalog/releases/rel-1/cover-candidates': {
          source: 'igdb',
          error: '',
          candidates: [
            { source: 'igdb', title: 'MK8', region: '', platform: '', width: 6, height: 8, token: 'tok' },
          ],
        }, // prettier-ignore
        'POST /api/catalog/cover-load': {},
        'POST /api/editor/work-1': { added: [], added_items: ['item-2'] },
      }),
    )
    await renderApp('/edit/work-1?release=rel-1&item=new-item')
    await click('find-cover')
    await click('cover-candidate')
    await vi.waitFor(() => expect(q('cover-dialog')).toBeNull())
    expect(cover()).toBe('/api/catalog/cover-preview?token=tok')
    await click('tree-item-1')
    await click('find-cover')
    await shown('cover-address')
    await type('[data-testid="cover-address"]', 'https://shop.example/box.png')
    q('cover-link')!.dispatchEvent(new Event('submit'))
    await vi.waitFor(() => expect(q('cover-dialog')).toBeNull())
    expect(cover()).toMatch(/^blob:/)
    expect(changing(calls)).toEqual([])
    await submit()
    await vi.waitFor(() => expect(changing(calls)).toHaveLength(1))
    expect(changing(calls)[0]!.body).toContain('"cover":{"token":"tok"}')
    expect(changing(calls)[0]!.body).toContain('"cover":{"upload":"item-1"}')
  })

  it('keeps a new cover when saving fails', async () => {
    mockApi(
      routes({
        'POST /api/editor/work-1': { status: 400, body: { detail: 'This file is not an image.' } },
      }),
    )
    await renderApp('/edit/work-1?item=item-1')
    await choose('item')
    await submit()
    await vi.waitFor(() => expect(q('edit-error')?.textContent).toContain('not an image'))
    expect(cover()).toMatch(/^blob:/)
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
      'tree-toggle',
      'field-finder',
      'new-release',
    ])
      expect(q(id)).toBeNull()
    // One copy: nothing to choose from.
    expect(q('editor-tree')).toBeNull()
    expect(q('editor-catalog')!.textContent).toContain('Booster')
    // Another box is another release, chosen in a dialog.
    await click('other-release')
    await shown('move-copy-dialog')
    await key('[data-testid="move-copy-dialog"]', 'Escape')
    await click('original-title')
    await submit()
    expect(saved(calls)).toEqual({
      work: null,
      releases: [],
      items: [{ id: 'item-1', title_override: '' }],
      new_releases: [],
      new_items: [],
      own: null,
    })
    await left()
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
    expect($<HTMLTextAreaElement>('#work-summary-en')!.value).toBe('Karts.')
    await click('work-summary-add-language')
    await type('#work-summary-language', 'German')
    await key('#work-summary-language', 'Enter')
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
    await left()
  })

  it('removes a trailer of one’s own', async () => {
    const own = { id: 'v-1', youtube_id: 'aaaaaaaaaa1', name: '', source: 'manual', hidden: false }
    const calls = mockApi(
      routes({ 'GET /api/catalog/works/work-1': makeWork({ releases: [release], videos: [own] }) }),
    )
    await renderApp('/edit/work-1')
    await shown('editor-work')
    await click('video-remove')
    await submit()
    expect(saved(calls)).toMatchObject({ work: { videos: [] } })
    await left()
  })

  it('offers their copies when there are several', async () => {
    mockApi(readOnly({}, [item, makeItem({ id: 'item-2', status: 'sold' })]))
    await renderApp('/edit/work-1', { user: plainUser })
    await shown('tree-item-2')
    expect(q('tree-item-1')!.getAttribute('aria-current')).toBe('true')
    expect(q('tree-work-1')!.tagName).toBe('DIV')
    // Told apart by number, place and what became of them; the release is only a heading.
    expect(q('tree-item-1')!.textContent).toMatch(/Copy 1.*Box/)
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
    await click('tree-work-1')
    expect($('#work-title')).toBeNull()
    expect(q('editor-work')!.textContent).toContain('Racing')
    expect(q('merge-work')).toBeNull()
  })
})
