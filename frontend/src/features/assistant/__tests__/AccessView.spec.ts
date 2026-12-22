import { DOMWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { layoutRoutes, makeLibrary } from '@/test/fixtures'
import { mockApi, renderApp, settle } from '@/test/utils'
import { fresh } from '../composables/useAccessTokens'

vi.mock('vue-sonner', async (original) => ({
  ...(await original<typeof import('vue-sonner')>()),
  toast: { success: vi.fn<(message: string) => void>(), error: vi.fn<(message: string) => void>() },
}))

const library = makeLibrary()
const token = {
  id: 't1',
  name: 'Laptop',
  hint: 'ab12',
  libraries: [{ id: library.id, name: library.name }],
  created_at: '2026-12-01T10:00:00Z',
  last_used_at: null,
}
const $ = (testId: string) => new DOMWrapper(document.querySelector(`[data-testid="${testId}"]`))
const exists = (testId: string) => !!document.querySelector(`[data-testid="${testId}"]`)

describe('AccessView', () => {
  beforeEach(() => {
    fresh.value = null
  })

  it('says so while an admin has not opened the access', async () => {
    mockApi({
      ...layoutRoutes(library),
      'GET /api/assistant/tokens': { enabled: false, sign_in: false, tokens: [] },
      'GET /api/assistant/connections': [],
    })
    await renderApp('/assistant/access')
    expect(exists('access-closed')).toBe(true)
    expect(exists('token-new')).toBe(false)
  })

  it('makes a token, shows its secret once and removes it again', async () => {
    const tokens: (typeof token)[] = []
    const calls = mockApi({
      ...layoutRoutes(library),
      'GET /api/assistant/tokens': () => ({ enabled: true, sign_in: false, tokens: [...tokens] }),
      'GET /api/assistant/connections': [],
      'POST /api/assistant/tokens': () => {
        tokens.push(token)
        return { token, secret: 'shelvd_secret-ab12' }
      },
      'DELETE /api/assistant/tokens/t1': () => {
        tokens.length = 0
        return null
      },
    })
    const { router } = await renderApp('/assistant/access')
    expect(exists('tokens-empty')).toBe(true)
    expect($('mcp-address').text()).toMatch(/\/api\/mcp$/)

    await router.push({ name: 'assistant-access-new' })
    await settle()
    // Nameless: asked for, nothing sent.
    await new DOMWrapper(document.querySelector('form')).trigger('submit')
    expect(exists('edit-error')).toBe(true)
    await new DOMWrapper(document.querySelector('#token-name')).setValue('Laptop')
    await $(`token-library-${library.id}`).trigger('click')
    await new DOMWrapper(document.querySelector('form')).trigger('submit')
    await settle()
    expect(calls.find((c) => c.method === 'POST')?.body).toEqual({
      name: 'Laptop',
      library_ids: [library.id],
    })

    expect(router.currentRoute.value.name).toBe('assistant-access')
    expect($('token-secret').text()).toContain('shelvd_secret-ab12')
    expect($('connect-command').text()).toMatch(
      /^claude mcp add --transport http shelvd \S+\/api\/mcp --header "Authorization: Bearer shelvd_secret-ab12"$/,
    )
    const writeText = vi.fn<(text: string) => Promise<void>>().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
    await $('copy-secret').trigger('click')
    expect(writeText).toHaveBeenCalledWith('shelvd_secret-ab12')
    expect($('token').text()).toContain('Laptop')
    expect($('token').text()).toContain('…ab12')
    expect($('token').text()).toContain(library.name)

    await $('token-remove').trigger('click')
    await settle()
    await $('confirm-button').trigger('click')
    await settle()
    expect(exists('tokens-empty')).toBe(true)
    expect(exists('token-secret')).toBe(false)
  })

  it('lists the apps that signed in and disconnects one', async () => {
    const connected = [
      {
        id: 'c1',
        name: 'Claude',
        host: 'claude.ai',
        libraries: [],
        created_at: '2026-12-01T10:00:00Z',
        last_used_at: '2026-12-02T10:00:00Z',
      },
    ]
    const calls = mockApi({
      ...layoutRoutes(library),
      'GET /api/assistant/tokens': { enabled: true, sign_in: true, tokens: [] },
      'GET /api/assistant/connections': () => [...connected],
      'DELETE /api/assistant/connections/c1': () => {
        connected.length = 0
        return null
      },
    })
    await renderApp('/assistant/access')
    expect($('connection').text()).toContain('Claude')
    expect($('connection').text()).toContain('claude.ai')
    expect($('connection').text()).toContain('All your libraries')

    await $('connection-remove').trigger('click')
    await settle()
    await $('confirm-button').trigger('click')
    await settle()
    expect(calls.some((c) => c.method === 'DELETE')).toBe(true)
    expect(exists('connection')).toBe(false)
    expect(exists('connections-empty')).toBe(true)
  })

  it('says nothing of signing in while only tokens are taken', async () => {
    mockApi({
      ...layoutRoutes(library),
      'GET /api/assistant/tokens': { enabled: true, sign_in: false, tokens: [] },
      'GET /api/assistant/connections': [],
    })
    await renderApp('/assistant/access')
    expect(exists('connections-empty')).toBe(false)
  })
})
