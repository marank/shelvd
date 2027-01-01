import { describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { useGroupLabel } from '@/lib/labels'
import { layoutRoutes, makeItem, makeLibrary, makeRelease, makeWork } from '@/test/fixtures'
import { useUiStore } from '@/stores/ui'
import { mockApi, pageText, plainUser, renderApp, renderComponent, settle } from '@/test/utils'

const n64 = {
  ...makeRelease().platform,
  id: 'p-n64',
  name: 'Nintendo 64',
  short_name: 'N64',
  manufacturer: 'Nintendo',
}
const release = makeRelease({
  id: 'rel-1',
  work_id: 'work-1',
  work_title: 'Mario Kart 8 Deluxe',
  release_number: 129,
  edition: 'Booster Course Pack',
  age_rating: 'USK 0',
  minimum_age: 0,
  players_offline: 4,
  players_online: 12,
  first_release_date: '1998-11-21',
  first_release_precision: 'day',
  franchises: [{ id: 'fr-mario', name: 'Mario' }],
  series: [{ id: 'series-mk', name: 'Mario Kart' }],
  game_modes: ['single_player', 'split_screen', 'Hover racing'],
  perspectives: ['third_person'],
  languages: {
    de: ['audio', 'interface'],
    en: ['audio', 'subtitles', 'interface'],
    fr: ['subtitles'],
    it: ['subtitles'],
    ja: ['audio'],
    'es-ES': ['subtitles'],
    Klingon: ['interface'],
  },
  summary: 'Race karts. '.repeat(40),
  facts: {
    hltb: {
      source: 'hltb',
      title: 'MK8',
      url: 'https://howlongtobeat.com/game/1',
      values: { main: 12.5, complete: 40 },
      status: 'ok',
      pinned: false,
      fetched_at: null,
    },
  },
  play_times: { source: 'hltb', main: 12.5, extra: null, complete: 40 },
})
const original = makeRelease({
  id: 'rel-n64',
  work_id: 'work-1',
  platform: n64,
  region: 'jp',
  release_date: '1998-11-21',
  sort_date: '1998-11-21',
})
const item = makeItem({
  id: 'item-1',
  release,
  title: 'Mein MK8',
  status: 'sold',
  overrides: ['title'],
  purchase_price: '49.90',
  location: {
    id: 'loc-1',
    name: 'Box',
    path: 'Office › Box',
    trail: [
      { name: 'Office', kind: 'room' },
      { name: 'Box', kind: 'box' },
    ],
  },
  owner: { id: 'p1', name: 'Lena' },
  active_loan: {
    id: 'loan-1',
    borrower: { id: 'p2', name: 'Max' },
    lent_on: '2026-01-01',
    due_on: null,
  },
})
const other = makeItem({ id: 'item-2', release: original, cover_url: '/media/n64.jpg' })
const term = (id: string, name: string, image: string | null = null) => ({
  id,
  name,
  description: '',
  image_url: image,
  works: [],
  published: [],
  related: [],
  company: null,
})

function routes(role = 'owner', extra: Record<string, unknown> = {}) {
  return {
    ...layoutRoutes(makeLibrary({ role })),
    'GET /api/libraries/lib-1/tree': { total: 0, group_by: [], nodes: [] },
    'GET /api/items/item-1': item,
    'GET /api/libraries/lib-1/items/item-1': item,
    'GET /api/catalog/releases/rel-1': release,
    'GET /api/catalog/works/work-1': makeWork({
      title: 'Mario Kart 8 Deluxe',
      releases: [release, original],
    }),
    'GET /api/libraries/lib-1/items': { count: 2, items: [item, other] },
    'GET /api/watchlist': [],
    'GET /api/lookup/providers': [
      { name: 'thegamesdb', label: 'TheGamesDB', kind: 'covers', enabled: true, covers: true },
      { name: 'igdb', label: 'IGDB', kind: 'metadata', enabled: true },
    ],
    'GET /api/catalog/franchises/fr-mario': term('fr-mario', 'Mario'),
    'GET /api/catalog/series/series-mk': {
      ...term('series-mk', 'Mario Kart'),
      works: [
        { id: 'work-1', title: 'Mario Kart 8 Deluxe', year: 2017, platforms: [], cover_url: null },
        { id: 'work-64', title: 'Mario Kart 64', year: 1996, platforms: [], cover_url: null },
      ],
    },
    'GET /api/catalog/companies/company-epd': term('company-epd', 'Nintendo EPD', '/media/epd.svg'),
    'GET /api/catalog/companies/company-nintendo': term('company-nintendo', 'Nintendo'),
    ...extra,
  }
}

const q = (selector: string) => document.querySelector(selector)
const all = (selector: string) => [...document.querySelectorAll(selector)]
const text = (selector: string) => q(selector)?.textContent ?? ''
async function openMenu() {
  q('[data-testid="game-menu"]')!.dispatchEvent(
    new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }),
  )
  await settle()
}
const shown = (...ids: string[]) => ids.filter((id) => q(`[data-testid="${id}"]`))

describe('the game page focused on a copy', () => {
  it('shows the copy, your copies, the release, the game and where to go', async () => {
    const calls = mockApi(
      routes('owner', {
        'POST /api/libraries/lib-1/loans/loan-1/return': {},
        'DELETE /api/libraries/lib-1/items/item-1': { status: 204 },
      }),
    )
    const { router } = await renderApp('/items/item-1')
    await vi.waitFor(() => expect(q('[data-testid="game-title"]')).not.toBeNull())
    // The head: the copy's title, the release number, no kicker; the game's text and figures.
    expect(text('[data-testid="game-title"]')).toContain('Mein MK8')
    expect(text('[data-testid="game-suffix"]')).toBe('#129')
    expect(q('[data-testid="game-kicker"]')).toBeNull()
    expect(q('[data-testid="level-trail"]')).toBeNull()
    expect(text('[data-testid="game-summary"]')).toContain('Race karts.')
    expect(text('[data-testid="hero-stats"]')).toContain('12.5 h')
    expect(text('[data-testid="hero-stats"]')).toContain('Max') // lent: a figure
    // Under the cover: franchise, series, developer (with logo) and publisher.
    await vi.waitFor(() =>
      expect(all('[data-testid="cover-column"] [data-testid="about-block"]')).toHaveLength(4),
    )
    const blocks = all('[data-testid="cover-column"] [data-testid="about-block"]')
    expect(blocks.map((b) => b.getAttribute('href'))).toEqual([
      '/franchises/fr-mario',
      '/series/series-mk',
      '/companies/company-epd',
      '/companies/company-nintendo',
    ])
    await vi.waitFor(() =>
      expect(blocks[2]!.querySelector('img')?.getAttribute('src')).toBe('/media/epd.svg'),
    )

    // This copy: its facts, its own values, its actions.
    const facts = text('[data-testid="copy-facts"]')
    for (const value of ['Office › Box', 'Lena', '49.90', 'Sold']) expect(facts).toContain(value)
    expect(q('[data-testid="own-values"]')).not.toBeNull()
    expect(q('[data-testid="edit-copy"]')!.getAttribute('href')).toBe('/edit/work-1?item=item-1')
    expect(q('[data-testid="lend-copy"]')).toBeNull() // it's lent

    // Your copies, this one outlined; the release's copies first.
    await vi.waitFor(() => expect(all('[data-testid="shelf-copy"]')).toHaveLength(2))
    const shelf = all('[data-testid="shelf-copy"]')
    expect(shelf.map((s) => s.getAttribute('href'))).toEqual(['/items/item-1', '/items/item-2'])
    expect(shelf[0]!.hasAttribute('data-current')).toBe(true)

    // This release and the game: every field with a value.
    const releaseFacts = text('[data-testid="release-section"]')
    for (const value of ['Booster Course Pack', 'USK 0', '4', '12', '0045496420253'])
      expect(releaseFacts).toContain(value)
    const game = q('[data-testid="game-section"]')!
    expect(game.querySelector('[data-field="game.first_release"]')!.textContent).toContain('(N64)')
    // Known names translated, unknown ones as IGDB gives them.
    expect(game.querySelector('[data-field="game.modes"]')!.textContent).toContain('Split screen')
    expect(game.querySelector('[data-field="game.modes"]')!.textContent).toContain('Hover racing')
    expect(text('[data-testid="play-time-bars"]')).toContain('40 h')
    // Where the times are from, with the way there.
    const source = q('[data-testid="play-time-source"]')!
    expect(source.textContent).toContain('HowLongToBeat')
    expect(source.querySelector('a')!.getAttribute('href')).toBe('https://howlongtobeat.com/game/1')

    // Languages: yours and English first, a few until opened.
    const languages = () => all('[data-language]').map((row) => row.getAttribute('data-language'))
    expect(languages()).toEqual(['en', 'fr', 'de', 'it', 'ja', 'Klingon'])
    expect(q('[data-language="de"] svg')).not.toBeNull()
    ;(q('[data-testid="languages-more"]') as HTMLElement).click()
    await settle()
    expect(languages()).toHaveLength(7)

    // All releases are folded in on a copy's page; opening them is remembered.
    expect(q('[data-testid="release-list"]')).toBeNull()
    ;(q('[data-testid="releases-section-toggle"]') as HTMLElement).click()
    await vi.waitFor(() => expect(q('[data-testid="release-list"]')).not.toBeNull())
    const rows = all('[data-testid="release-row"]')
    expect(rows.map((r) => r.getAttribute('href'))).toEqual([
      '/releases/rel-n64',
      '/releases/rel-1',
    ])
    expect(rows[1]!.hasAttribute('data-current')).toBe(true)
    expect(rows[0]!.textContent).toContain('1 copy')
    expect(all('[data-testid="timeline-dot"]')).toHaveLength(2)
    expect(useUiStore().gameSections).toEqual({
      'item.releases': true,
    })

    // More of the series, without this game.
    await vi.waitFor(() =>
      expect(text('[data-testid="series-section"]')).toContain('Mario Kart 64'),
    )
    expect(text('[data-testid="series-section"]')).not.toContain('Mario Kart 8 Deluxe')
    expect(q('[data-testid="series-link"]')!.getAttribute('href')).toBe('/series/series-mk')

    // Further: the release and the game, the sources we know an address for.
    expect(q('[data-testid="link-work"]')!.getAttribute('href')).toBe('/works/work-1')
    expect(q('[data-testid="link-release"]')!.getAttribute('href')).toBe('/releases/rel-1')
    expect(q('[data-testid="link-external"]')!.getAttribute('href')).toBe(
      'https://howlongtobeat.com/game/1',
    )

    // The release's and the game's sections lead to their part of the editor.
    expect(q('[data-testid="section-edit-release"]')!.getAttribute('href')).toBe(
      '/edit/work-1?item=item-1&level=release&back=/items/item-1',
    )
    expect(q('[data-testid="section-edit-work"]')!.getAttribute('href')).toBe(
      '/edit/work-1?item=item-1&level=work&back=/items/item-1',
    )

    // The menu: copy, release and game together, with one way into the editor.
    await openMenu()
    expect(shown('return-copy', 'find-cover', 'move-release', 'merge-work')).toHaveLength(4)
    expect(shown('edit-release', 'edit-work')).toEqual([])
    expect(text('[data-testid="menu-edit"]').trim()).toBe('Edit')
    expect(q('[data-testid="menu-edit"]')!.getAttribute('href')).toBe('/edit/work-1?item=item-1')
    expect(q('[data-testid="match-metadata"]')!.getAttribute('href')).toContain(
      '/works/work-1/metadata/igdb',
    )
    ;(q('[data-testid="return-copy"]') as HTMLElement).click()
    await vi.waitFor(() => expect(calls.some((c) => c.path.endsWith('/return'))).toBe(true))
    await openMenu()
    ;(q('[data-testid="delete-copy"]') as HTMLElement).click()
    await settle()
    ;(q('[data-testid="confirm-delete"]') as HTMLElement).click()
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/works/work-1'))
  })

  it('offers who only keeps copies to edit the copy', async () => {
    const fixed = { ...release, can_edit: false }
    const own = { ...item, active_loan: null, release: fixed }
    mockApi(
      routes('editor', {
        'GET /api/items/item-1': own,
        'GET /api/libraries/lib-1/items/item-1': own,
        'GET /api/catalog/works/work-1': makeWork({ can_edit: false, releases: [fixed] }),
      }),
    )
    await renderApp('/items/item-1', { user: plainUser })
    await vi.waitFor(() => expect(q('[data-testid="edit-copy"]')).not.toBeNull())
    await openMenu()
    expect(text('[data-testid="menu-edit"]').trim()).toBe('Edit copy')
    expect(shown('edit-release', 'edit-work', 'merge-work')).toEqual([])
    expect(shown('section-edit-release', 'section-edit-work')).toEqual([])
    // The cover search opens over the page.
    document.querySelector<HTMLElement>('[data-testid="find-cover"]')!.click()
    await vi.waitFor(() => expect(q('[data-testid="cover-dialog"]')).not.toBeNull())
    expect(text('[data-testid="cover-dialog"]')).toContain('only for this copy')
  })

  it('is read-only for viewers', async () => {
    const own = { ...item, active_loan: null, release: { ...release, can_edit: false } }
    mockApi(
      routes('viewer', {
        'GET /api/items/item-1': own,
        'GET /api/libraries/lib-1/items/item-1': own,
        'GET /api/catalog/works/work-1': makeWork({ can_edit: false, releases: [own.release] }),
      }),
    )
    await renderApp('/items/item-1', { user: plainUser })
    await vi.waitFor(() => expect(q('[data-testid="copy-facts"]')).not.toBeNull())
    expect(shown('edit-copy', 'lend-copy', 'add-copy')).toEqual([])
    await openMenu()
    expect(
      shown('menu-edit', 'edit-release', 'edit-work', 'find-cover', 'delete-copy', 'merge-work'),
    ).toEqual([])
  })

  it('says when a copy is unknown or invisible', async () => {
    mockApi(routes('owner', { 'GET /api/items/:id': { status: 404, body: { detail: 'Gone.' } } }))
    await renderApp('/items/nope')
    await vi.waitFor(() => expect(pageText()).toContain('Not found'))
  })
})

describe('the game page focused on a release', () => {
  it('says whose release it is and adds or tracks copies of it', async () => {
    const calls = mockApi(
      routes('owner', {
        'GET /api/libraries/lib-1/items': { count: 1, items: [other] },
        'POST /api/libraries/lib-1/items': { status: 201, body: { ...item, id: 'item-new' } },
      }),
    )
    const { router } = await renderApp('/releases/rel-1')
    await vi.waitFor(() => expect(q('[data-testid="kicker-game"]')).not.toBeNull())
    expect(q('[data-testid="kicker-game"]')!.getAttribute('href')).toBe('/works/work-1')
    expect(text('[data-testid="game-title"]')).toContain('Mario Kart 8 Deluxe')
    expect(text('[data-testid="game-suffix"]')).toBe('#129')
    expect(q('[data-testid="copy-section"]')).toBeNull()
    // None of this release: watch it; your copy of another release is still shown.
    await vi.waitFor(() => expect(q('[data-testid="track-button"]')).not.toBeNull())
    expect(all('[data-testid="shelf-copy"]')).toHaveLength(1)
    expect(q('[data-testid="release-list"]')).not.toBeNull() // open here
    expect(q('[data-testid="release-row"][data-current]')!.getAttribute('href')).toBe(
      '/releases/rel-1',
    )
    expect(shown('link-work', 'link-release')).toEqual(['link-work'])
    ;(q('[data-testid="add-copy"]') as HTMLElement).click()
    await vi.waitFor(() =>
      expect(router.currentRoute.value.fullPath).toBe('/edit/work-1?item=item-new'),
    )
    expect(calls.find((c) => c.method === 'POST')!.body).toMatchObject({ release_id: 'rel-1' })
  })

  it('marks a release that waits for review', async () => {
    mockApi(
      routes('owner', {
        'GET /api/catalog/releases/rel-1': { ...release, review_status: 'pending' },
      }),
    )
    await renderApp('/releases/rel-1')
    await vi.waitFor(() =>
      expect(q('[data-testid="release-section"] [data-testid="unreviewed"]')).not.toBeNull(),
    )
  })
})

describe('the game page focused on the game', () => {
  it('shows the game, your copies of any release and what others track', async () => {
    mockApi(
      routes('owner', {
        'GET /api/catalog/works/work-1': makeWork({
          releases: [release, original],
          review_status: 'pending',
        }),
        'GET /api/watchlist': [
          {
            id: 'tr-1',
            release: original,
            releases: [original],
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
      }),
    )
    await renderApp('/works/work-1')
    await vi.waitFor(() => expect(text('[data-testid="game-kicker"]')).toContain('2 releases'))
    expect(q('[data-testid="game-suffix"]')).toBeNull()
    // A copy's cover while the game has none of its own.
    await vi.waitFor(() =>
      expect(q('[data-testid="cover-column"] img')?.getAttribute('src')).toBe('/media/n64.jpg'),
    )
    // No release in front: no release section, no publisher under the cover.
    expect(q('[data-testid="release-section"]')).toBeNull()
    expect(text('[data-testid="cover-column"]')).not.toContain('Publisher')
    expect(q('[data-testid="game-section"] [data-testid="unreviewed"]')).not.toBeNull()
    expect(q('[data-testid="release-row"][data-current]')).toBeNull()
    await vi.waitFor(() => expect(text('[data-testid="others-tracking"]')).toContain('bob'))
    expect(shown('link-work', 'link-release')).toEqual([])
    await openMenu()
    expect(text('[data-testid="edit-work"]').trim()).toBe('Edit')
    expect(shown('edit-work', 'merge-work', 'edit-release', 'delete-copy')).toEqual([
      'edit-work',
      'merge-work',
    ])
  })

  it('asks to pick a release when you have none', async () => {
    mockApi(routes('owner', { 'GET /api/libraries/lib-1/items': { count: 0, items: [] } }))
    await renderApp('/works/work-1')
    await vi.waitFor(() => expect(text('[data-testid="no-copies"]')).toContain('pick a release'))
    expect(q('[data-testid="add-copy"]')).toBeNull()
  })
})

describe('play info', () => {
  it("is named in the reader's language where we know the name", async () => {
    let label!: ReturnType<typeof useGroupLabel>
    mockApi({})
    await renderComponent(
      defineComponent({
        setup() {
          label = useGroupLabel()
          return () => null
        },
      }),
    )
    expect(label('game.perspectives', 'isometric')).toBe("Bird's-eye / isometric")
    expect(label('game.modes', 'coop')).toBe('Co-op')
    expect(label('game.languages', 'Klingon')).toBe('Klingon')
  })

  it('tells what the game is based on and what a collection contains', async () => {
    const game = (id: string, title: string) => ({ id, title, year: 1996, cover_url: null })
    mockApi(
      routes('owner', {
        'GET /api/catalog/works/work-1': makeWork({
          releases: [release],
          based_on: game('w-0', 'The First One'),
          parts: [game('w-2', 'Part One'), game('w-3', 'Part Two')],
        }),
      }),
    )
    await renderApp('/works/work-1')
    await vi.waitFor(() => expect(q('[data-testid="relation-basedOn"]')).not.toBeNull())
    expect(q('[data-testid="relation-basedOn"] a')!.getAttribute('href')).toBe('/works/w-0')
    expect(all('[data-testid="relation-parts"] a').map((a) => a.textContent.trim())).toEqual([
      'Part One',
      'Part Two',
    ])
    expect(q('[data-testid="relation-versions"]')).toBeNull()
  })

  it('says no more of the first release than is known', async () => {
    const dated = { release_date: '2027-01-01', release_precision: 'day' } as const
    const coarse = {
      ...release,
      ...dated,
      first_release_date: '2027-01-01',
      first_release_precision: 'quarter' as const,
    }
    mockApi(routes('owner', { 'GET /api/catalog/works/work-1': makeWork({ releases: [coarse] }) }))
    await renderApp('/works/work-1')
    await vi.waitFor(() => expect(q('[data-field="game.first_release"]')).not.toBeNull())
    const shown = q('[data-field="game.first_release"]')!.textContent
    expect(shown).toContain('Q1 2027')
    // Out on 1 January on some platform isn't "some time in the first quarter".
    expect(shown).not.toContain('(')
  })

  it('goes without a first release, play times and known sources', async () => {
    const bare = {
      ...release,
      first_release_date: null,
      first_release_precision: 'day' as const,
      languages: {},
      play_times: null,
      facts: {
        opencritic: {
          source: 'opencritic',
          title: 'MK8',
          url: 'https://opencritic.com/game/1',
          values: {},
          status: 'ok',
          pinned: false,
          fetched_at: null,
        },
      },
    }
    mockApi(
      routes('owner', {
        'GET /api/catalog/works/work-1': makeWork({ releases: [bare] }),
        'GET /api/lookup/providers': [],
      }),
    )
    await renderApp('/works/work-1')
    await vi.waitFor(() => expect(q('[data-testid="game-section"]')).not.toBeNull())
    expect(q('[data-field="game.first_release"]')).toBeNull()
    expect(q('[data-testid="language-table"]')).toBeNull()
    expect(q('[data-testid="play-time-bars"]')).toBeNull()
    expect(text('[data-testid="link-external"]')).toContain('opencritic')
  })
})

describe('your play status', () => {
  it('lists a line per platform and saves what is picked', async () => {
    const state = (platform: typeof n64, status: string, manual: boolean) => ({
      id: `play-${platform.id}`,
      work_id: 'work-1',
      platform,
      status,
      completed: false,
      finished_on: null,
      manual,
      updated_at: '2026-01-01T00:00:00Z',
    })
    let states = [state(n64, 'started', false)]
    const calls = mockApi(
      routes('owner', {
        'GET /api/play': () => states,
        'PUT /api/play/work-1/:platform': (call: { body: unknown }) => {
          states = [{ ...state(n64, 'finished', true), ...(call.body as object) }]
          return states[0]
        },
      }),
    )
    await renderApp('/items/item-1')
    await vi.waitFor(() => expect(all('[data-testid="play-state"]')).toHaveLength(2))
    // The copy's platform first, then the other copy's – noted from play time there.
    const rows = () => all('[data-testid="play-state"]')
    expect(rows().map((row) => row.getAttribute('data-platform'))).toEqual([
      'platform-switch',
      'p-n64',
    ])
    const status = (row: Element) => row.querySelector('select') as HTMLSelectElement
    expect(rows().map((row) => status(row).value)).toEqual(['unplayed', 'started'])
    expect(rows()[0]!.querySelector('[data-testid="play-auto"]')).toBeNull()
    expect(rows()[1]!.querySelector('[data-testid="play-auto"]')).not.toBeNull()
    expect(q('[data-testid="play-add"]')).toBeNull() // no platform left to add

    status(rows()[1]!).value = 'finished'
    status(rows()[1]!).dispatchEvent(new Event('change'))
    await vi.waitFor(() => expect(q('[data-testid="play-completed"]')).not.toBeNull())
    const put = () => calls.filter((c) => c.method === 'PUT')
    expect(put()[0]!.path).toBe('/api/play/work-1/p-n64')
    expect(put()[0]!.body).toEqual({ status: 'finished', completed: false, finished_on: null })
    expect(rows()[1]!.querySelector('[data-testid="play-auto"]')).toBeNull()

    // A finished game can say 100 % and when.
    ;(q('[data-testid="play-completed"]') as HTMLElement).click()
    await vi.waitFor(() => expect(put()).toHaveLength(2))
    expect(put()[1]!.body).toEqual({ status: 'finished', completed: true, finished_on: null })
    const day = q('[data-testid="play-finished-on"]') as HTMLInputElement
    day.value = '2026-03-01'
    day.dispatchEvent(new Event('change'))
    await vi.waitFor(() => expect(put()).toHaveLength(3))
    expect(put()[2]!.body).toMatchObject({ status: 'finished', finished_on: '2026-03-01' })
  })

  it('rates the game from 1 to 10, and takes a rating back', async () => {
    let rating: number | null = null
    const calls = mockApi(
      routes('owner', {
        'GET /api/play/ratings/work-1': () => ({ work_id: 'work-1', rating }),
        'PUT /api/play/ratings/work-1': (call: { body: unknown }) => {
          rating = (call.body as { rating: number }).rating
          return { work_id: 'work-1', rating }
        },
        'DELETE /api/play/ratings/work-1': () => ({ status: 204 }),
      }),
    )
    await renderApp('/works/work-1')
    await vi.waitFor(() => expect(all('[data-testid="play-rate"]')).toHaveLength(10))
    const buttons = () => all('[data-testid="play-rate"]') as HTMLButtonElement[]
    const pressed = () =>
      buttons()
        .filter((button) => button.getAttribute('aria-pressed') === 'true')
        .map((button) => button.getAttribute('aria-label'))
    const shown = () => all('[data-testid="play-rate-shown"]')[0]!.textContent
    expect(pressed()).toEqual([])
    expect(shown()).toBe('–')
    // Under the mouse: what a click would give.
    const mouse = { pointerType: 'mouse' }
    buttons()[5]!.dispatchEvent(new PointerEvent('pointerenter', mouse))
    await settle()
    expect(shown()).toBe('6')
    buttons()[5]!.parentElement!.dispatchEvent(new PointerEvent('pointerleave', mouse))

    buttons()[8]!.click()
    await vi.waitFor(() => expect(pressed()).toEqual(['Rate 9 out of 10']))
    expect(shown()).toBe('9')
    await vi.waitFor(() => expect(buttons()[8]!.disabled).toBe(false))
    const sent = () =>
      calls.filter((c) => c.path === '/api/play/ratings/work-1' && c.method !== 'GET')
    expect(sent()[0]).toMatchObject({ method: 'PUT', body: { rating: 9 } })
    // A tap on the rating itself: not rated.
    buttons()[8]!.click()
    await vi.waitFor(() => expect(pressed()).toEqual([]))
    expect(sent()[1]!.method).toBe('DELETE')
  })

  it('plays a trailer in place, and asks YouTube only then', async () => {
    const names = ['Launch Trailer', 'Gameplay', '', 'Interview', 'Hidden']
    const videos = names.map((name, i) => ({
      id: `v-${i}`,
      youtube_id: `aaaaaaaaaa${i}`,
      name,
      source: 'igdb',
      hidden: name === 'Hidden',
    }))
    mockApi(
      routes('owner', {
        'GET /api/catalog/works/work-1': makeWork({ releases: [release, original], videos }),
      }),
    )
    await renderApp('/works/work-1')
    await vi.waitFor(() => expect(q('[data-testid="videos-section"]')).not.toBeNull())
    const tiles = () => all('[data-testid="videos-section"] li')
    expect(tiles()).toHaveLength(3)
    ;(q('[data-testid="videos-more"]') as HTMLElement).click()
    await settle()
    expect(tiles()).toHaveLength(4)
    expect(text('[data-testid="videos-section"]')).not.toContain('Hidden')
    const still = tiles()[0]!.querySelector('img')!
    expect(still.getAttribute('src')).toBe('/api/catalog/videos/v-0/image')
    expect(q('iframe')).toBeNull()
    // A video that is gone has no still.
    still.dispatchEvent(new Event('error'))
    await settle()
    expect(tiles()[0]!.querySelector('img')).toBeNull()

    tiles()[0]!.querySelector('button')!.click()
    await settle()
    const player = q('iframe')!
    expect(player.getAttribute('src')).toContain('youtube-nocookie.com/embed/aaaaaaaaaa0')
    expect(player.getAttribute('referrerpolicy')).toBe('strict-origin-when-cross-origin')
    // One at a time.
    tiles()[1]!.querySelector('button')!.click()
    await settle()
    expect(all('iframe')).toHaveLength(1)
  })

  it('says when the description is in another language', async () => {
    mockApi(
      routes('owner', {
        'GET /api/catalog/releases/rel-1': { ...release, summary_language: 'de' },
      }),
    )
    await renderApp('/releases/rel-1')
    await vi.waitFor(() =>
      expect(text('[data-testid="summary-language"]')).toContain('Only in German'),
    )
  })

  it('offers the game’s other platforms', async () => {
    mockApi(routes('owner', { 'GET /api/libraries/lib-1/items': { count: 0, items: [] } }))
    await renderApp('/releases/rel-1')
    await vi.waitFor(() => expect(all('[data-testid="play-state"]')).toHaveLength(1))
    const add = q(
      '[data-testid="play-add"] select, select[data-testid="play-add"]',
    ) as HTMLSelectElement
    expect([...add.options].map((o) => o.value)).toEqual(['', 'p-n64'])
    add.value = 'p-n64'
    add.dispatchEvent(new Event('change'))
    await settle()
    expect(all('[data-testid="play-state"]')).toHaveLength(2)
    expect(q('[data-testid="play-add"]')).toBeNull()
  })
})
