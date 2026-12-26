import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it, vi } from 'vitest'
import type { User } from '@/api/types'
import { mockApi, settle, testUser } from '@/test/utils'
import { useAuthStore } from '../auth'
import { useUiStore } from '../ui'

const PATCH = 'PATCH /api/account/preferences'
const person = (preferences: User['preferences'] = {}): User => ({ ...testUser, preferences })

function start(user: User | null) {
  setActivePinia(createPinia())
  const auth = useAuthStore()
  const ui = useUiStore()
  auth.user = user
  return { auth, ui }
}

describe('settings of the account', () => {
  it('come with the person and are sent together', async () => {
    const calls = mockApi({ [PATCH]: { status: 204 } })
    const { ui } = start(person({ grid_size: 'l', searches: ['kart'] }))
    expect([ui.gridSize, ui.termSort, ui.searches]).toEqual(['l', 'name', ['kart']])
    await ui.saveSettings()
    expect(calls).toHaveLength(0)
    ui.rememberSearch('zelda')
    ui.termSort = 'uses'
    ui.collapsed['lib|field'] = ['a']
    await vi.waitFor(() => expect(calls).toHaveLength(1))
    expect(calls[0]!.body).toEqual({
      searches: ['zelda', 'kart'],
      term_sort: 'uses',
      collapsed: { 'lib|field': ['a'] },
    })
  })

  it('takes along what the browser had, unless the account knows better', async () => {
    localStorage.setItem('shelvd.grid-size', '"s"')
    localStorage.setItem('shelvd.term-sort', '"uses"')
    localStorage.setItem('shelvd.searches', '[1]')
    const calls = mockApi({ [PATCH]: { status: 204 } })
    const { ui } = start(person({ grid_size: 'l' }))
    expect([ui.gridSize, ui.termSort, ui.searches]).toEqual(['l', 'uses', []])
    // Not gone before the server has it.
    expect(localStorage.getItem('shelvd.term-sort')).not.toBeNull()
    await ui.saveSettings()
    expect(calls.map((c) => c.body)).toEqual([{ term_sort: 'uses' }])
    expect(localStorage.length).toBe(0)
  })

  it('sends again what did not get through', async () => {
    let down = true
    const calls = mockApi({
      [PATCH]: () => {
        if (down) throw new Error('offline')
        return { status: 204 }
      },
    })
    const { ui } = start(person())
    ui.gridSize = 's'
    await ui.saveSettings()
    down = false
    ui.foldersOpen = false
    window.dispatchEvent(new Event('pagehide'))
    await settle()
    expect(calls.at(-1)!.body).toEqual({ grid_size: 's', folders_open: false })
  })

  it('are nobody’s while no one is signed in', async () => {
    const calls = mockApi({ [PATCH]: { status: 204 } })
    const { auth, ui } = start(null)
    ui.gridSize = 's'
    await ui.saveSettings()
    auth.user = person()
    expect(ui.gridSize).toBe('m')
    expect(calls).toHaveLength(0)
  })
})
