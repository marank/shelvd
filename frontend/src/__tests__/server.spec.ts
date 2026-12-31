import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/api/errors'
import { retry, retryDelay, serverUp, whenThere } from '@/api/server'
import { useAuthStore } from '@/stores/auth'
import { mockApi, testUser } from '@/test/utils'

describe('a server that is being restarted', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    setActivePinia(createPinia())
  })
  afterEach(() => void vi.useRealTimers())

  it('is waited for, and whoever was signed in still is', async () => {
    const answers = [{ status: 502 }, { status: 503 }, testUser]
    mockApi({ 'GET /api/auth/me': () => answers.shift() })
    const auth = useAuthStore()
    const away = vi.fn<() => void>()
    const done = whenThere(() => auth.fetchMe(), away)
    await vi.advanceTimersByTimeAsync(1900)
    expect(auth.user).toBeNull()
    await vi.advanceTimersByTimeAsync(2200)
    await done
    expect(auth.user).toEqual(testUser)
    expect(away).toHaveBeenCalledOnce()
  })

  it('is not mistaken for one that says nobody is signed in', async () => {
    mockApi({ 'GET /api/auth/me': { status: 401 } })
    await expect(useAuthStore().fetchMe()).resolves.toBeNull()
  })

  it('is up once it answers', async () => {
    const answers = [502, 200]
    const ask = vi.fn<typeof fetch>(() =>
      Promise.resolve(new Response(null, { status: answers.shift() })),
    )
    vi.stubGlobal('fetch', ask)
    const up = serverUp()
    await vi.advanceTimersByTimeAsync(2100)
    await up
    expect(ask).toHaveBeenCalledTimes(2)
  })

  it('gets more patience from queries than a mistake does', () => {
    for (const error of [new ApiError(502, ''), new TypeError('Failed to fetch')]) {
      expect(retry(20, error)).toBe(true)
      expect(retryDelay(0, error)).toBe(2000)
    }
    for (const error of [new ApiError(404, ''), new TypeError('x is undefined')]) {
      expect(retry(0, error)).toBe(true)
      expect(retry(1, error)).toBe(false)
    }
  })
})
