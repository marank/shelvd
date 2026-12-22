import { DOMWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { makeLibrary } from '@/test/fixtures'
import { mockApi, renderApp, settle } from '@/test/utils'
import { browser } from '../composables/useConnections'

const games = makeLibrary()
const films = makeLibrary({ id: 'library-2', name: 'Films' })
const client = { name: 'Claude', host: 'claude.ai', redirect_host: 'claude.ai', local: false }
const PAGE =
  '/oauth/authorize?response_type=code&client_id=https%3A%2F%2Fclaude.ai%2Fclient&state=s1&resource=a&resource=b'
const $ = (testId: string) => new DOMWrapper(document.querySelector(`[data-testid="${testId}"]`))
const exists = (testId: string) => !!document.querySelector(`[data-testid="${testId}"]`)

describe('ConnectView', () => {
  const go = vi.spyOn(browser, 'go')
  beforeEach(() => {
    go.mockReset()
    go.mockImplementation(() => undefined)
  })

  it('says who asks, takes the libraries picked and sends the browser back', async () => {
    const calls = mockApi({
      'GET /api/libraries': [games, films],
      'GET /api/assistant/connect': { client, library_ids: [films.id], redirect: null },
      'POST /api/assistant/connect': { redirect: 'https://claude.ai/callback?code=abc' },
    })
    await renderApp(PAGE)
    expect($('ConnectView').text()).toContain('Connect Claude?')
    expect($('connect-host').text()).toBe('claude.ai')
    expect($('connect-back').text()).toBe('claude.ai')
    // The client's request reaches the server as it came, repeated parameters too.
    const asked = calls.find((c) => c.path === '/api/assistant/connect')
    expect(asked?.query.get('client_id')).toBe('https://claude.ai/client')
    expect(asked?.query.getAll('resource')).toEqual(['a', 'b'])

    await $(`connect-library-${games.id}`).trigger('click')
    await $('connect-allow').trigger('click')
    await settle()
    const answer = calls.find((c) => c.method === 'POST')
    expect(answer?.body).toEqual({ allow: true, library_ids: [films.id, games.id] })
    expect(answer?.query.get('state')).toBe('s1')
    expect(go).toHaveBeenCalledWith('https://claude.ai/callback?code=abc')
  })

  it('tells the client when the person says no', async () => {
    const calls = mockApi({
      'GET /api/libraries': [games],
      'GET /api/assistant/connect': {
        client: { ...client, redirect_host: 'localhost', local: true },
        library_ids: [],
        redirect: null,
      },
      'POST /api/assistant/connect': {
        redirect: 'http://localhost:1/callback?error=access_denied',
      },
    })
    await renderApp(PAGE)
    expect($('connect-back').text()).toBe('A program on this computer')
    // One library: nothing to pick.
    expect(exists(`connect-library-${games.id}`)).toBe(false)
    await $('connect-deny').trigger('click')
    await settle()
    expect(calls.find((c) => c.method === 'POST')?.body).toEqual({ allow: false, library_ids: [] })
    expect(go).toHaveBeenCalledWith('http://localhost:1/callback?error=access_denied')
  })

  it('sends a request the client got wrong straight back', async () => {
    mockApi({
      'GET /api/libraries': [games],
      'GET /api/assistant/connect': {
        client: null,
        library_ids: [],
        redirect: 'https://claude.ai/callback?error=invalid_request',
      },
    })
    await renderApp(PAGE)
    expect(go).toHaveBeenCalledWith('https://claude.ai/callback?error=invalid_request')
    expect(exists('connect-allow')).toBe(false)
  })

  it('shows why an app can not be connected and sends nobody anywhere', async () => {
    mockApi({
      'GET /api/libraries': [games],
      'GET /api/assistant/connect': () =>
        new Response(JSON.stringify({ detail: "This app isn't allowed to connect." }), {
          status: 400,
        }),
    })
    await renderApp(PAGE)
    expect($('connect-refused').text()).toBe("This app isn't allowed to connect.")
    expect(go).not.toHaveBeenCalled()
  })

  it('asks to sign in first and comes back to the request', async () => {
    mockApi({ 'GET /api/auth/options': { registration: false } })
    const { router } = await renderApp(PAGE, { user: null })
    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.next).toBe(router.resolve(PAGE).fullPath)
  })
})
