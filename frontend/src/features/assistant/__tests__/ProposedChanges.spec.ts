import { describe, expect, it } from 'vitest'
import { layoutRoutes, makeLibrary } from '@/test/fixtures'
import { mockApi, renderApp, settle } from '@/test/utils'

const field = (name: string, old: string[], now: string[], isNew = false) => ({
  name,
  old: old.map((value) => ({ name: value, is_new: false })),
  new: now.map((value) => ({ name: value, is_new: isNew })),
})
const release = {
  id: 'r1',
  level: 'release',
  work_id: 'w1',
  title: 'Celeste',
  platform: 'Nintendo Switch',
  region: 'jp',
  edition: 'Classics',
  cover_url: null,
  cover_aspect: null,
  badge: { name: 'Nintendo Switch', short_name: 'Switch', manufacturer: 'Nintendo' },
  fields: [field('publisher', ['Sega'], ['Super Rare Games'], true)],
}
const copy = {
  ...release,
  id: 'i1',
  level: 'item',
  title: 'Mario Kart',
  fields: [
    field('owner', [], ['Robin']),
    field('tags', ['Co-op', 'Old'], ['Co-op', 'Kids']),
    field('purchase_price', ['12.50'], []),
    field('acquired_on', [], ['2020-01-31']),
    field('condition', ['good'], ['like_new']),
  ],
}
const set = (entries: unknown[], extra: object = {}) => ({
  id: 'c1',
  status: 'open',
  library: 'Games',
  library_id: 'lib-1',
  applied_at: null,
  version: 'v1',
  entries,
  view: null,
  ...extra,
})

async function show(routes: Record<string, unknown>) {
  const calls = mockApi({ ...layoutRoutes(makeLibrary()), ...routes })
  const { wrapper } = await renderApp('/assistant/changes/c1')
  await settle()
  return { calls, find: (id: string) => wrapper.find(`[data-testid="${id}"]`), wrapper }
}

describe('proposed changes', () => {
  it('shows old and new values and applies what is ticked', async () => {
    const { calls, find, wrapper } = await show({
      'GET /api/assistant/changes/c1': set([release, copy]),
      'POST /api/assistant/changes/c1/apply': set([copy], { status: 'applied' }),
    })
    const [first, second] = wrapper.findAll('[data-testid="change-entry"]')
    expect(first!.text()).toMatch(/Release\s*Switch\s*Japan · Classics/)
    expect(first!.find('[data-testid="change-old"]').text()).toBe('Sega')
    expect(first!.find('[data-testid="change-new"]').text()).toContain('will be added')
    expect(second!.text()).toContain('€12.50')
    expect(second!.text()).toContain('Jan 31, 2020')
    expect(second!.text()).toContain('Like new')
    const chips = second!.findAll('[data-testid="change-list"] li')
    expect(chips.map((c) => [c.text(), c.attributes('data-change')])).toEqual([
      ['Co-op', 'kept'],
      ['Old', 'removed'],
      ['Kids', 'added'],
    ])
    expect(second!.find('a').attributes('href')).toBe('/items/i1')
    expect(find('changes-shared').exists()).toBe(true)

    await wrapper.findAll('[data-testid="change-pick"]')[0]!.trigger('click')
    expect(find('changes-apply').text()).toBe('Apply 1')
    await find('changes-apply').trigger('click')
    await settle()
    expect(calls.find((c) => c.method === 'POST')!.body).toEqual({
      version: 'v1',
      skip: ['r1'],
      skip_view: false,
    })
    expect(find('proposed-changes').attributes('data-status')).toBe('applied')
    expect(find('changes-apply').exists()).toBe(false)
  })

  it("shows the person's own play status and rating, which are nobody else's", async () => {
    const played = {
      ...release,
      id: 'p1',
      level: 'play',
      region: '',
      edition: '',
      fields: [
        field('play_status', ['unplayed'], ['finished']),
        field('finished_on', [], ['2026-12-01']),
        field('completed_100_percent', [], ['yes']),
      ],
    }
    const rated = { ...played, id: 'p2', level: 'rating', platform: '', badge: null }
    const { find, wrapper } = await show({
      'GET /api/assistant/changes/c1': set([
        played,
        { ...rated, fields: [field('my_rating', [], ['9'])] },
      ]),
    })
    const [first, second] = wrapper.findAll('[data-testid="change-entry"]')
    expect(first!.text()).toContain('Your play status')
    expect(first!.text()).toContain('Unplayed')
    expect(first!.text()).toContain('Finished')
    expect(first!.text()).toContain('Dec 1, 2026')
    expect(first!.text()).toContain('100 %')
    expect(second!.text()).toContain('Your rating')
    expect(second!.text()).toContain('9 / 10')
    // They lead to the game, and change nothing for other people.
    expect(first!.find('a').attributes('href')).toBe('/works/w1')
    expect(find('changes-shared').exists()).toBe(false)
  })

  it('says the same change to several entries once and picks them together', async () => {
    const old = (id: string, publisher: string) => ({
      ...release,
      id,
      title: `Game ${id}`,
      fields: [field('publisher', [publisher], ['Super Rare Games'])],
    })
    const { find, wrapper } = await show({
      'GET /api/assistant/changes/c1': set([old('a', 'Headup'), old('b', 'Sega'), copy]),
    })
    const groups = wrapper.findAll('[data-testid="change-group"]')
    expect(groups).toHaveLength(2)
    expect(groups[0]!.find('header').text()).toContain('2 releases')
    expect(groups[0]!.findAll('[data-testid="change-new"]')).toHaveLength(1)
    expect(groups[0]!.findAll('[data-testid="change-before"]').map((b) => b.text())).toEqual([
      'Before Headup',
      'Before Sega',
    ])
    await find('change-pick-group').trigger('click')
    expect(find('changes-apply').text()).toBe('Apply 1')
    await find('change-pick-group').trigger('click')
    expect(find('changes-apply').text()).toBe('Apply 3')
  })

  it('shows the changes again when something is different by now', async () => {
    let loads = 0
    const { find } = await show({
      'GET /api/assistant/changes/c1': () => set([release], { version: `v${++loads}` }),
      'POST /api/assistant/changes/c1/apply': { status: 409, body: { detail: 'Check again.' } },
    })
    await find('changes-apply').trigger('click')
    await settle()
    expect(find('changes-error').text()).toBe('Check again.')
    expect(loads).toBe(2)
  })

  it('folds long proposals and can be discarded', async () => {
    let status = 'open'
    const many = Array.from({ length: 12 }, (_, i) => ({ ...copy, id: `i${i}` }))
    const { find, wrapper } = await show({
      'GET /api/assistant/changes/c1': () => set(status === 'open' ? many : [], { status }),
      'POST /api/assistant/changes/c1/discard': () => {
        status = 'discarded'
        return { status: 204 }
      },
    })
    expect(wrapper.findAll('[data-testid="change-entry"]')).toHaveLength(10)
    expect(find('changes-apply').text()).toBe('Apply 12')
    expect(find('changes-shared').exists()).toBe(false)
    await find('changes-unfold').trigger('click')
    expect(wrapper.findAll('[data-testid="change-entry"]')).toHaveLength(12)
    await find('changes-discard').trigger('click')
    await settle()
    expect(find('changes-discarded').exists()).toBe(true)
  })

  it('says when there is nothing left to change, or no such proposal', async () => {
    const nothing = await show({ 'GET /api/assistant/changes/c1': set([]) })
    expect(nothing.find('changes-none').exists()).toBe(true)
    expect(nothing.find('changes-apply').attributes('disabled')).toBeDefined()
    const gone = await show({
      'GET /api/assistant/changes/c1': { status: 404, body: { detail: 'Gone.' } },
    })
    expect(gone.find('changes-gone').text()).toBe('Gone.')
  })
})

describe('a proposed view', () => {
  const view = {
    name: 'Short and unplayed',
    filters: [
      { field: 'play.anywhere', op: '=', values: ['unplayed'] },
      { field: 'game.time_main', op: '<=', values: ['10'] },
    ],
    match: 'all',
    sort: ['-game.critic_score', 'game.title'],
    group_by: ['platform.name'],
    layout: 'grid',
    count: 7,
    overview_id: null,
  }

  it('says what it shows, is added on its own and leads there', async () => {
    const { calls, find, wrapper } = await show({
      'GET /api/assistant/changes/c1': set([], { view }),
      'POST /api/assistant/changes/c1/apply': set([], {
        status: 'applied',
        view: { ...view, count: null, overview_id: 'ov-1' },
      }),
    })
    const card = find('proposed-view')
    expect(card.text()).toContain('Short and unplayed')
    expect(find('view-count').text()).toBe('Shows 7 copies right now')
    expect(wrapper.findAll('[data-testid="view-filter"]').map((f) => f.text())).toEqual([
      'Play status › on any platform is Unplayed',
      'Play time (main) at most 10',
    ])
    expect(card.text()).toContain('Critic score (descending), Title')
    expect(card.text()).toContain('Platform')
    // Nothing else in it: no word of changes, nothing to tick.
    expect(wrapper.find('[data-testid="changes-none"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="view-pick"]').exists()).toBe(false)
    expect(find('changes-apply').text()).toBe('Apply')
    await find('changes-apply').trigger('click')
    await settle()
    expect(calls.find((c) => c.path.endsWith('/apply'))!.body).toEqual({
      version: 'v1',
      skip: [],
      skip_view: false,
    })
    expect(find('view-open').attributes('href')).toBe('/l/lib-1?v=ov-1')
  })

  it('can be left out of a proposal that changes something too', async () => {
    const { calls, find } = await show({
      'GET /api/assistant/changes/c1': set([release], { view }),
      'POST /api/assistant/changes/c1/apply': set([release], { status: 'applied' }),
    })
    expect(find('changes-apply').text()).toBe('Apply 2')
    await find('view-pick').trigger('click')
    await settle()
    expect(find('changes-apply').text()).toBe('Apply 1')
    await find('changes-apply').trigger('click')
    await settle()
    expect(calls.find((c) => c.path.endsWith('/apply'))!.body).toMatchObject({ skip_view: true })
  })
})

describe('the list of proposals', () => {
  const row = (id: string, extra: object = {}) => ({
    id,
    status: 'open',
    library: 'Games',
    created_at: '2026-12-20T10:00:00Z',
    applied_at: null,
    total: 4,
    fields: ['publisher', 'tags'],
    games: ['Celeste', 'Mario Kart'].map((title) => ({
      title,
      cover_url: null,
      cover_aspect: null,
    })),
    more_games: 2,
    view: null,
    ...extra,
  })

  it('is reached from the user menu, which counts what is waiting', async () => {
    mockApi({
      ...layoutRoutes(makeLibrary()),
      'GET /api/lookup/providers': [{ key: 'mcp', name: 'MCP', kind: 'assistant', enabled: true }],
      'GET /api/assistant/changes/count': { count: 2 },
      'GET /api/assistant/changes': [
        row('c1'),
        row('c2', { total: 0, fields: [], games: [], more_games: 0 }),
        row('c3', { status: 'applied', applied_at: '2026-12-21T10:00:00Z', total: 1 }),
      ],
    })
    const { wrapper } = await renderApp('/assistant/changes')
    await settle()
    expect(wrapper.find('[data-testid="open-changes"]').text()).toBe('2')
    const rows = wrapper.findAll('[data-testid="change-sets-open"] [data-testid="change-set"]')
    expect(rows.map((r) => r.attributes('href'))).toEqual([
      '/assistant/changes/c1',
      '/assistant/changes/c2',
    ])
    expect(rows[0]!.text()).toContain('Celeste, Mario Kart')
    expect(rows[0]!.text()).toContain('+2')
    expect(rows[0]!.text()).toContain('Publisher')
    expect(rows[0]!.text()).toContain('4 changes · Games · Dec 20, 2026')
    expect(rows[1]!.text()).toContain('Nothing left to change')
    expect(wrapper.find('[data-testid="change-sets-applied"]').text()).toContain('Dec 21, 2026')
  })

  it('says when there is none', async () => {
    mockApi({ ...layoutRoutes(makeLibrary()), 'GET /api/assistant/changes': [] })
    const { wrapper } = await renderApp('/assistant/changes')
    await settle()
    expect(wrapper.find('[data-testid="change-sets-empty"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="open-changes"]').exists()).toBe(false)
  })
})
