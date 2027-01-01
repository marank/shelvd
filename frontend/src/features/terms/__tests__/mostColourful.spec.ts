import { afterEach, describe, expect, it, vi } from 'vitest'
import { mostColourful } from '../components/mostColourful'

/** jsdom draws nothing: each picture is one colour, named by its address. */
const COLOURS: Record<string, number[]> = {
  grey: [90, 90, 90],
  red: [220, 20, 30],
  dark: [30, 5, 5],
}

function draw() {
  let drawn = ''
  vi.stubGlobal(
    'Image',
    class {
      src = ''
      decode = () => (this.src in COLOURS ? Promise.resolve() : Promise.reject(new Error('gone')))
    },
  )
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
    drawImage: (image: { src: string }) => (drawn = image.src),
    getImageData: () => ({ data: new Uint8ClampedArray([...COLOURS[drawn]!, 255]) }),
  } as unknown as RenderingContext)
}

describe('the most colourful picture', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('is the one with the strongest colours, broken ones aside', async () => {
    draw()
    expect(await mostColourful(['grey', 'gone', 'red', 'dark'])).toBe('red')
  })

  it('is the first where nothing can be drawn or loaded', async () => {
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
    expect(await mostColourful(['grey', 'red'])).toBe('grey')
    draw()
    expect(await mostColourful(['gone', 'lost'])).toBe('gone')
    expect(await mostColourful([])).toBeUndefined()
  })
})
