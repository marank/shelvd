import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flyCover } from '../flyCover'

const name = (selector: string) =>
  document.querySelector<HTMLElement>(selector)!.style.viewTransitionName

function motion(reduce: boolean) {
  vi.stubGlobal('matchMedia', () => ({ matches: reduce }))
}

describe('a cover flying to its page', () => {
  const card = () => document.querySelector('#card')
  const open = vi.fn<() => Promise<void>>(() => {
    document.body.insertAdjacentHTML('beforeend', '<div data-fly-to></div>')
    return Promise.resolve()
  })

  beforeEach(() => {
    open.mockClear()
    document.body.innerHTML = '<button id="card"><div data-testid="cover"></div></button>'
  })
  afterEach(() => {
    Reflect.deleteProperty(document, 'startViewTransition')
  })

  it('has one name on both pages, and none afterwards', async () => {
    motion(false)
    const seen: string[] = []
    const start = (update: () => Promise<void>) => {
      seen.push(name('[data-testid="cover"]'))
      const finished = update().then(() => {
        seen.push(name('[data-testid="cover"]'), name('[data-fly-to]'))
      })
      return { ready: Promise.reject(new Error('skipped')), finished }
    }
    Object.assign(document, { startViewTransition: start })
    await flyCover(card(), open)
    expect(seen).toEqual(['cover', '', 'cover'])
    expect(name('[data-fly-to]')).toBe('')
    expect(document.documentElement.dataset.flying).toBeUndefined()
  })

  it('just opens the page without view transitions, a cover or wanted motion', async () => {
    motion(false)
    await flyCover(card(), open)
    const start = vi.fn<() => void>()
    Object.assign(document, { startViewTransition: start })
    await flyCover(null, open)
    motion(true)
    await flyCover(card(), open)
    expect(open).toHaveBeenCalledTimes(3)
    expect(start).not.toHaveBeenCalled()
  })
})
