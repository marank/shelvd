import { describe, expect, it } from 'vitest'
import { layoutRoutes, makeLibrary } from '@/test/fixtures'
import { mockApi, plainUser, renderApp, settle, testUser } from '@/test/utils'

const base = () => layoutRoutes(makeLibrary())
const account = (extra: object = {}) => ({
  id: 'u2',
  username: 'robin',
  email: 'robin@example.com',
  is_staff: false,
  is_active: true,
  date_joined: '2026-01-05T10:00:00Z',
  last_login: null,
  ...extra,
})

describe('the own account', () => {
  it('changes name, address and password', async () => {
    const calls = mockApi({
      ...base(),
      'PATCH /api/account': { ...testUser, username: 'Kim' },
      'POST /api/account/password': null,
    })
    const { wrapper } = await renderApp('/account')
    await settle()
    await wrapper.find('#account-username').setValue('Kim')
    await wrapper.find('#account-current').setValue('old-secret')
    await wrapper.find('#account-new').setValue('a-new-secret-77')
    await wrapper.find('#account-again').setValue('something else')
    await wrapper.find('form').trigger('submit')
    await settle()
    expect(wrapper.text()).toContain('The two new passwords differ.')
    expect(calls.some((c) => c.method !== 'GET')).toBe(false)

    await wrapper.find('#account-again').setValue('a-new-secret-77')
    await wrapper.find('form').trigger('submit')
    await settle()
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({
      username: 'Kim',
      email: testUser.email,
    })
    expect(calls.find((c) => c.path.endsWith('/password'))!.body).toEqual({
      current: 'old-secret',
      new: 'a-new-secret-77',
    })
  })

  it('is in the user menu; the users only for admins', async () => {
    mockApi(base())
    const { wrapper } = await renderApp('/account', { user: plainUser })
    await settle()
    expect(wrapper.find('#account-username').exists()).toBe(true)
    expect(wrapper.find('[data-testid="nav-users"]').exists()).toBe(false)
  })
})

describe('the users, for admins', () => {
  it('lists them and adds one', async () => {
    const calls = mockApi({
      ...base(),
      'GET /api/users': [
        account({
          id: testUser.id,
          username: 'alice',
          is_staff: true,
          last_login: '2026-12-20T10:00:00Z',
        }),
        account({ is_active: false }),
      ],
      'POST /api/users': account({ id: 'u3', username: 'kim' }),
    })
    const { wrapper, router } = await renderApp('/users')
    await settle()
    expect(wrapper.find('[data-testid="nav-users"]').exists()).toBe(true)
    const rows = wrapper.findAll('[data-testid="user-row"]')
    expect(rows[0]!.text()).toMatch(/alice\s*robin@example.com\s*Admin\s*Dec 20, 2026/)
    expect(rows[1]!.text()).toMatch(/robin\s*robin@example.com\s*Locked\s*–/)

    await router.push('/users/new')
    await settle()
    await wrapper.find('#user-username').setValue('kim')
    await wrapper.find('#user-password').setValue('a-new-secret-77')
    await wrapper.find('[data-testid="user-admin"]').trigger('click')
    expect(wrapper.find('[data-testid="user-locked"]').exists()).toBe(false)
    await wrapper.find('form').trigger('submit')
    await settle()
    expect(calls.find((c) => c.method === 'POST')!.body).toEqual({
      username: 'kim',
      email: '',
      password: 'a-new-secret-77',
      is_staff: true,
    })
    expect(router.currentRoute.value.name).toBe('users')
  })

  it('locks an account and sets a new password, but not on oneself', async () => {
    const calls = mockApi({
      ...base(),
      'GET /api/users': [],
      'GET /api/users/u2': account(),
      'PATCH /api/users/u2': account({ is_active: false }),
      'POST /api/users/u2/password': null,
      [`GET /api/users/${testUser.id}`]: account({
        id: testUser.id,
        username: 'alice',
        is_staff: true,
      }),
    })
    const { wrapper, router } = await renderApp('/users/u2')
    await settle()
    expect(wrapper.find('#user-username').attributes('disabled')).toBeDefined()
    await wrapper.find('[data-testid="user-locked"]').trigger('click')
    await wrapper.find('#user-password').setValue('a-new-secret-77')
    await wrapper.find('form').trigger('submit')
    await settle()
    expect(calls.find((c) => c.method === 'PATCH')!.body).toEqual({
      email: 'robin@example.com',
      is_staff: false,
      is_active: false,
    })
    expect(calls.find((c) => c.path.endsWith('/password'))!.body).toEqual({
      password: 'a-new-secret-77',
    })

    await router.push(`/users/${testUser.id}`)
    await settle()
    expect(wrapper.find('[data-testid="user-admin"]').exists()).toBe(false)
  })

  it('is closed to everybody else', async () => {
    mockApi(base())
    const { router } = await renderApp('/users', { user: plainUser })
    await settle()
    expect(router.currentRoute.value.name).toBe('forbidden')
  })
})
