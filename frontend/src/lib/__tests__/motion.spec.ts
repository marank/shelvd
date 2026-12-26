import { expect, it, vi } from 'vitest'
import { skipEntrance } from '../motion'

it('ends what a page plays as it appears, and nothing else', () => {
  document.body.innerHTML = '<div class="page"></div>'
  skipEntrance()
  const named = (animationName: string) => ({ animationName, finish: vi.fn<() => void>() })
  const [rise, spin] = [named('rise'), named('spin')]
  Object.assign(document.querySelector('.page')!, { getAnimations: () => [rise, spin] })
  skipEntrance()
  expect(rise.finish).toHaveBeenCalledOnce()
  expect(spin.finish).not.toHaveBeenCalled()
})
