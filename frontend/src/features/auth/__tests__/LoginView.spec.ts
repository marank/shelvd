import { describe, expect, it, vi } from 'vitest'
import { browser } from '@/lib/browser'
import { SOURCE_URL } from '@/lib/source'
import { useAuthStore } from '@/stores/auth'
import { mockApi, pageText, renderApp, settle, testUser } from '@/test/utils'

describe('login', () => {
  it('redirects anonymous users to the login page and back after signing in', async () => {
    const calls = mockApi({
      'POST /api/auth/login': ({ body }: { body: unknown }) =>
        (body as { password: string }).password === 'right'
          ? testUser
          : { status: 400, body: { detail: 'Invalid username or password.' } },
      'GET /api/libraries': [],
    })
    const { router, wrapper } = await renderApp('/lists', { user: null })
    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.next).toBe('/lists')
    // The AGPL's offer of the source, already before signing in.
    const source = document.querySelector('[data-testid="source-link"]')!
    expect(source.textContent).toContain('free software (AGPL-3.0)')
    expect(source.querySelector('a')!.getAttribute('href')).toBe(SOURCE_URL)

    // Phones neither capitalise nor correct a user name.
    expect(wrapper.find('#username').attributes()).toMatchObject({
      autocapitalize: 'none',
      autocorrect: 'off',
      spellcheck: 'false',
    })

    await wrapper.find('#username').setValue('alice')
    await wrapper.find('#password').setValue('wrong')
    await wrapper.find('form').trigger('submit')
    await settle()
    expect(pageText()).toContain('Invalid username or password.')

    await wrapper.find('#password').setValue('right')
    await wrapper.find('form').trigger('submit')
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/lists'))
    expect(calls.filter((c) => c.path === '/api/auth/login')).toHaveLength(2)
  })

  it('starts afresh when somebody else signs in after a session ended', async () => {
    const other = { ...testUser, id: '00000000-0000-0000-0000-000000000002' }
    mockApi({ 'POST /api/auth/login': other, 'GET /api/libraries': [] })
    const go = vi.spyOn(browser, 'go').mockImplementation(() => {})
    const { router, wrapper } = await renderApp('/lists')
    useAuthStore().clear()
    await router.push('/login?next=/lists')
    await settle()
    await wrapper.find('#username').setValue('bob')
    await wrapper.find('#password').setValue('right')
    await wrapper.find('form').trigger('submit')
    await vi.waitFor(() => expect(go).toHaveBeenCalledWith('/'))
    expect(router.currentRoute.value.name).toBe('login')
  })

  it('offers registering only where the server allows it', async () => {
    mockApi({ 'GET /api/auth/options': { registration: false } })
    const closed = await renderApp('/login', { user: null })
    await settle()
    expect(document.querySelector('[data-testid="register-link"]')).toBeNull()
    // The register page of such a server leads to signing in.
    await closed.router.push('/register')
    await vi.waitFor(() => expect(closed.router.currentRoute.value.name).toBe('login'))
    closed.wrapper.unmount()

    mockApi({ 'GET /api/auth/options': { registration: true } })
    await renderApp('/login', { user: null })
    await vi.waitFor(() =>
      expect(document.querySelector('[data-testid="register-link"]')).not.toBeNull(),
    )
  })

  it('registers a new account', async () => {
    mockApi({
      'GET /api/auth/options': { registration: true },
      'POST /api/auth/register': { status: 201, body: testUser },
      'GET /api/libraries': [],
    })
    const { router, wrapper } = await renderApp('/register', { user: null })
    await wrapper.find('#username').setValue('alice')
    await wrapper.find('#email').setValue('a@example.com')
    await wrapper.find('#password').setValue('long-password')
    await wrapper.find('form').trigger('submit')
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('home'))
  })
})
