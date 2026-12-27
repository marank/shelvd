import { DOMWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeItem, makeLibrary, makeWork } from '@/test/fixtures'
import { mockApi, ndjson, renderApp, settle } from '@/test/utils'
import { useAssistantChat } from '../composables/useAssistant'

const library = makeLibrary()
const provider = (name: string, enabled: boolean) => ({
  name,
  label: name === 'claude' ? 'Claude' : 'MCP',
  kind: 'assistant',
  enabled,
})
const game = {
  id: 'w1',
  title: 'Sonic Rush',
  cover_url: null,
  cover_aspect: null,
  platforms: ['Nintendo DS'],
  hours: 6,
  play_status: 'paused',
  reason: 'Short, and you already started it.',
}
const $ = (testId: string) => new DOMWrapper(document.querySelector(`[data-testid="${testId}"]`))
const all = (testId: string) => [...document.querySelectorAll(`[data-testid="${testId}"]`)]
const exists = (testId: string) => all(testId).length > 0

/** Click the wand; the panel is a chunk of its own and takes a moment to arrive. */
async function open() {
  await $('assistant-button').trigger('click')
  await vi.waitFor(() => expect(exists('assistant-panel')).toBe(true))
  await settle()
}

function routes(providers: unknown[], extra: Record<string, unknown> = {}) {
  return mockApi({ ...layoutRoutes(library), 'GET /api/lookup/providers': providers, ...extra })
}

describe('the assistant', () => {
  beforeEach(() => {
    useAssistantChat().reset()
  })

  it('has no button until a model is set up – the MCP way in is not one', async () => {
    routes([provider('claude', false), provider('mcp', true)])
    await renderApp(`/l/${library.id}`)
    expect(exists('assistant-button')).toBe(false)
  })

  it('answers a question with cards and keeps the conversation going', async () => {
    let answers = 0
    const calls = routes([provider('claude', true)], {
      'POST /api/assistant/ask': () =>
        ++answers === 1
          ? ndjson(
              { type: 'step', text: 'Looking through your games …' },
              {
                type: 'answer',
                text: 'Try this one.',
                games: [game],
                sources: [{ url: 'https://www.games.example/review', title: 'A review' }],
                remaining: 29,
              },
            )
          : ndjson({ type: 'answer', text: 'About six hours.', games: [], remaining: 28 }),
    })
    const { router } = await renderApp(`/l/${library.id}`)
    // Left of "add a game", and nothing of the panel is loaded before the first click.
    const buttons = [...document.querySelectorAll('header button[data-testid]')].map((b) =>
      b.getAttribute('data-testid'),
    )
    expect(buttons.indexOf('assistant-button')).toBeLessThan(buttons.indexOf('add-button'))
    expect(exists('assistant-panel')).toBe(false)

    await open()
    expect($('assistant-empty').text()).toContain(library.name)
    expect($('assistant-empty').text()).toContain('Claude')
    await new DOMWrapper(all('assistant-suggestion')[0]).trigger('click')
    await settle()

    const asked = () => calls.filter((c) => c.path === '/api/assistant/ask').map((c) => c.body)
    expect(asked()[0]).toEqual({
      library_id: library.id,
      messages: [{ role: 'user', text: 'What should I play next?', games: [] }],
    })
    expect($('assistant-answer').text()).toContain('Try this one.')
    // What it read on the web is linked, and opens apart from the app.
    const source = $('assistant-sources').find('a')
    expect(source.text()).toBe('games.example')
    expect(source.attributes()).toMatchObject({
      href: 'https://www.games.example/review',
      target: '_blank',
      rel: 'noopener noreferrer',
    })
    const card = $('assistant-game')
    expect(card.attributes('href')).toBe('/works/w1')
    expect(card.text()).toContain('Sonic Rush')
    expect(card.text()).toContain('Nintendo DS')
    expect(card.text()).toContain('about 6 h')
    expect(card.text()).toContain('Paused')
    expect(card.text()).toContain('Short, and you already started it.')
    expect($('assistant-remaining').text()).toBe('29 questions left today')

    // A follow-up takes what was said along, the shown games by id and title.
    await $('assistant-input').setValue('How long is it?')
    await $('assistant-input').trigger('keydown', { key: 'Enter' })
    await settle()
    expect(asked()[1]).toEqual({
      library_id: library.id,
      messages: [
        { role: 'user', text: 'What should I play next?', games: [] },
        { role: 'assistant', text: 'Try this one.', games: [{ id: 'w1', title: 'Sonic Rush' }] },
        { role: 'user', text: 'How long is it?', games: [] },
      ],
    })
    expect(all('assistant-answer')).toHaveLength(2)

    // Closing keeps the conversation, a new one clears it.
    await $('assistant-close').trigger('click')
    expect($('assistant-panel').isVisible()).toBe(false)
    await $('assistant-button').trigger('click')
    expect(all('assistant-question')).toHaveLength(2)
    await $('assistant-new').trigger('click')
    expect(exists('assistant-empty')).toBe(true)
    expect(router.currentRoute.value.path).toBe(`/l/${library.id}`)
  })

  it('says what went wrong and asks again on request', async () => {
    let tries = 0
    const calls = routes([provider('claude', true)], {
      'POST /api/assistant/ask': () => {
        if (++tries === 1) return { status: 429, body: { detail: 'Used up for today.' } }
        return ndjson({ type: 'answer', text: 'Now it works.', games: [], remaining: 0 })
      },
    })
    await renderApp(`/l/${library.id}`)
    await open()
    await $('assistant-input').setValue('Anything?')
    await new DOMWrapper(document.querySelector('[data-testid=assistant-panel] form')).trigger(
      'submit',
    )
    await settle()
    expect($('assistant-error').text()).toContain('Used up for today.')
    expect(exists('assistant-answer')).toBe(false)

    await $('assistant-error').find('button').trigger('click')
    await settle()
    expect(exists('assistant-error')).toBe(false)
    expect($('assistant-answer').text()).toContain('Now it works.')
    expect(all('assistant-question')).toHaveLength(1)
    expect(calls.filter((c) => c.path === '/api/assistant/ask')).toHaveLength(2)
    expect($('assistant-remaining').text()).toBe('0 questions left today')
  })

  it('shows what is being looked up while the answer is in the making', async () => {
    const encoder = new TextEncoder()
    let lines!: ReadableStreamDefaultController<Uint8Array>
    const write = (line: unknown) => lines.enqueue(encoder.encode(JSON.stringify(line) + '\n'))
    routes([provider('claude', true)], {
      'POST /api/assistant/ask': () =>
        new Response(new ReadableStream<Uint8Array>({ start: (c) => void (lines = c) })),
    })
    await renderApp(`/l/${library.id}`)
    await open()
    await $('assistant-input').setValue('Something short?')
    await $('assistant-input').trigger('keydown', { key: 'Enter' })
    await vi.waitFor(() =>
      expect($('assistant-pending').text()).toBe('Looking through your collection …'),
    )

    write({ type: 'step', text: 'Looking through your games: RPG …' })
    await vi.waitFor(() =>
      expect($('assistant-pending').text()).toBe('Looking through your games: RPG …'),
    )
    // A line may come in pieces.
    const line = JSON.stringify({ type: 'step', text: 'Reading up on Sonic Rush …' }) + '\n'
    lines.enqueue(encoder.encode(line.slice(0, 20)))
    lines.enqueue(encoder.encode(line.slice(20)))
    await vi.waitFor(() => expect($('assistant-pending').text()).toBe('Reading up on Sonic Rush …'))

    // No answer after all: the reason is the last line, and the question can be asked again.
    write({ type: 'error', text: 'Claude could not be reached.', remaining: 12 })
    lines.close()
    await vi.waitFor(() => expect(exists('assistant-pending')).toBe(false))
    expect($('assistant-error').text()).toContain('Claude could not be reached.')
    expect($('assistant-remaining').text()).toBe('12 questions left today')
    expect(exists('assistant-answer')).toBe(false)
  })

  it('shows what an answer changed on the wishlist', async () => {
    const calls = routes([provider('claude', true)], {
      'GET /api/watchlist': [],
      'POST /api/assistant/ask': () =>
        ndjson({ type: 'answer', text: 'It is on your wishlist.', games: [], remaining: 9 }),
    })
    await renderApp('/wishlist')
    await open()
    const read = () => calls.filter((c) => c.path === '/api/watchlist').length
    const before = read()
    await $('assistant-input').setValue('Put Hades on my wishlist')
    await $('assistant-input').trigger('keydown', { key: 'Enter' })
    await vi.waitFor(() => expect(read()).toBe(before + 1))
  })

  it('sends the open game along once, unless it is taken off', async () => {
    const copy = makeItem({ library_id: library.id })
    const work = makeWork({ id: 'w-2', title: 'Hades' })
    const calls = routes([provider('claude', true)], {
      [`GET /api/items/${copy.id}`]: copy,
      [`GET /api/libraries/${library.id}/items/${copy.id}`]: copy,
      [`GET /api/libraries/${library.id}/items`]: { count: 0, items: [], sections: [] },
      [`GET /api/catalog/works/${copy.release.work_id}`]: makeWork({ id: copy.release.work_id }),
      'GET /api/catalog/works/w-2': work,
      'POST /api/assistant/ask': () =>
        ndjson({ type: 'answer', text: 'Fine.', games: [], remaining: 5 }),
    })
    const attached = () =>
      calls
        .filter((c) => c.path === '/api/assistant/ask')
        .map(
          (c) =>
            (c.body as { messages: { role: string; attached?: unknown }[] }).messages
              .filter((m) => m.role === 'user')
              .at(-1)?.attached,
        )
    const say = async (text: string) => {
      await $('assistant-input').setValue(text)
      await $('assistant-input').trigger('keydown', { key: 'Enter' })
      await settle()
    }
    const { router } = await renderApp(`/items/${copy.id}`)
    await open()
    await vi.waitFor(() => expect(exists('assistant-attached')).toBe(true))
    expect($('assistant-attached').text()).toContain(copy.release.title)
    await say('This one is sealed')
    // It is now part of the conversation: shown with the question, not above the field again.
    expect($('assistant-sent-game').text()).toContain(copy.release.title)
    expect(exists('assistant-attached')).toBe(false)
    await say('And complete')

    // Another game, taken off; opened anew it is back.
    await router.push('/works/w-2')
    await vi.waitFor(() => expect($('assistant-attached').text()).toContain('Hades'))
    await $('assistant-detach').trigger('click')
    expect(exists('assistant-attached')).toBe(false)
    await say('What next?')
    expect(attached()).toEqual([{ kind: 'item', id: copy.id }, undefined, undefined])
    await router.push(`/items/${copy.id}`)
    await settle()
    await router.push('/works/w-2')
    await vi.waitFor(() => expect(exists('assistant-attached')).toBe(true))
    // Nothing is open beside the library's list.
    await router.push(`/l/${library.id}`)
    await vi.waitFor(() => expect(exists('assistant-attached')).toBe(false))
  })

  it('counts a connection that ends without an answer as failed', async () => {
    routes([provider('claude', true)], {
      'POST /api/assistant/ask': () => ndjson({ type: 'step', text: 'Looking …' }),
    })
    await renderApp(`/l/${library.id}`)
    await open()
    await $('assistant-input').setValue('Anything?')
    await $('assistant-input').trigger('keydown', { key: 'Enter' })
    await vi.waitFor(() => expect(exists('assistant-error')).toBe(true))
    expect($('assistant-error').text()).toContain("That didn't work.")
  })

  it('shows proposed changes below the answer and mentions them in the next question', async () => {
    const calls = routes([provider('claude', true)], {
      'POST /api/assistant/ask': () =>
        ndjson({ type: 'answer', text: 'Prepared.', games: [], changes: ['c1'], remaining: 5 }),
      'GET /api/assistant/changes/c1': {
        id: 'c1',
        status: 'open',
        library: library.name,
        applied_at: null,
        library_id: library.id,
        version: 'v1',
        entries: [],
        view: null,
      },
    })
    await renderApp(`/l/${library.id}`)
    await open()
    for (const text of ['Mario Kart belongs to Robin', 'Thanks']) {
      await $('assistant-input').setValue(text)
      await $('assistant-input').trigger('keydown', { key: 'Enter' })
      await settle()
    }
    expect(exists('proposed-changes')).toBe(true)
    const asked = calls.filter((c) => c.path === '/api/assistant/ask').at(-1)!.body
    expect((asked as { messages: unknown[] }).messages[1]).toEqual({
      role: 'assistant',
      text: 'Prepared.',
      games: [],
      changes: ['c1'],
    })
  })
})
