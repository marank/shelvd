import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it } from 'vitest'
import { useUiStore } from '../ui'

describe('how many columns lists have', () => {
  it('takes over what used to be a switch', () => {
    localStorage.setItem('shelvd.list-columns', 'true')
    localStorage.setItem(
      'shelvd.browse',
      JSON.stringify({
        genres: { columns: false, listSize: 'l' },
        series: { columns: true },
        people: { columns: 4 },
        loans: { layout: 'table' },
      }),
    )
    setActivePinia(createPinia())
    const ui = useUiStore()
    expect(ui.listColumns).toBe('auto')
    expect(ui.browse).toEqual({
      genres: { columns: 1, listSize: 'l' },
      series: { columns: 'auto' },
      people: { columns: 4 },
      loans: { layout: 'table' },
    })
  })
})
