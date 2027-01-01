const SIDE = 16

/** How much colour a picture has (0–1): strong and bright counts, grey and near black don't. */
function colourOf(pixels: Uint8ClampedArray): number {
  let sum = 0
  for (let i = 0; i < pixels.length; i += 4) {
    const [r, g, b] = [pixels[i]!, pixels[i + 1]!, pixels[i + 2]!]
    sum += (Math.max(r, g, b) - Math.min(r, g, b)) / 255
  }
  return sum / (pixels.length / 4)
}

/** The picture with the most colour among our own ones; the first if none can be looked at. */
export async function mostColourful(sources: string[]): Promise<string | undefined> {
  const context = document.createElement('canvas').getContext('2d', { willReadFrequently: true })
  if (!context || sources.length < 2) return sources[0]
  const images = await Promise.allSettled(
    sources.map(async (src) => {
      const image = new Image()
      image.src = src
      await image.decode()
      return { src, image }
    }),
  )
  let best = { src: sources[0], colour: -1 }
  for (const result of images) {
    if (result.status === 'rejected') continue
    const { src, image } = result.value
    context.drawImage(image, 0, 0, SIDE, SIDE)
    const colour = colourOf(context.getImageData(0, 0, SIDE, SIDE).data)
    if (colour > best.colour) best = { src, colour }
  }
  return best.src
}
