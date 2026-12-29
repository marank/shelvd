import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import type { Release } from '@/api/types'
import CoverImage from '@/components/app/CoverImage.vue'
import { coverFrame, framedAspect, frameLayout, type CoverFrame } from '@/lib/coverFrame'

/** A strip ten times as wide as high, half of it solid. */
const frame: CoverFrame = {
  position: 'top',
  size: 20,
  url: '/strip.svg',
  aspect: 10,
  solid: 0.5,
  name: 'PS5',
}
const release = (fromGame: boolean, set = true) =>
  ({
    cover_from_game: fromGame,
    platform: { name: 'PlayStation 5', short_name: 'PS5', frame: set ? frame : null },
  }) as Release

describe('cover frames', () => {
  it('are only for covers that are the game’s, on platforms with a frame', () => {
    expect(coverFrame(release(true))).toEqual(frame)
    expect(coverFrame(release(false))).toBeNull()
    expect(coverFrame(release(true, false))).toBeNull()
    expect(coverFrame(undefined)).toBeNull()
  })

  it('make room for a strip’s solid part, whatever the picture’s shape', () => {
    expect(framedAspect(1, null)).toBe(1)
    expect(framedAspect(1, { ...frame, position: 'top-left' })).toBe(1)
    expect(framedAspect(1, frame)).toBeCloseTo(1 / 1.05, 5)
    expect(framedAspect(2, frame)).toBeCloseTo(1 / 0.55, 5)
    expect(framedAspect(0.7, { ...frame, position: 'left', aspect: 0.1 })).toBeCloseTo(0.75, 5)
  })

  it('lay the graphic along its side or into its corner', () => {
    const top = frameLayout(1, frame)
    expect(top.graphic).toEqual({ top: '0', width: '100%', height: '9.524%' })
    expect(top.picture).toEqual({ inset: '0', top: '4.762%' })
    const right = frameLayout(0.75, { ...frame, position: 'right', aspect: 0.25, solid: 1 })
    expect(right.graphic).toEqual({ right: '0', height: '100%', width: '25%' })
    expect(right.picture).toEqual({ inset: '0', right: '25%' })
    const corner = frameLayout(0.5, { ...frame, position: 'bottom-right', aspect: 1 })
    expect(corner.graphic).toEqual({ bottom: '0', right: '0', width: '20%', height: '10%' })
    expect(corner.picture).toEqual({ inset: '0' })
  })

  it('go around the cover', async () => {
    const wrapper = mount(CoverImage, {
      props: { src: '/art.jpg', title: 'Celeste', aspect: 1, frame },
    })
    const mark = () => wrapper.find('[data-testid="cover-frame"]')
    expect(mark().attributes()).toMatchObject({ src: '/strip.svg', alt: 'PS5' })
    expect(wrapper.attributes('style')).toContain('aspect-ratio: 0.95')
    // Without a known shape the picture tells it once it is there.
    await wrapper.setProps({ aspect: null })
    const picture = wrapper.find('img[alt="Celeste"]')
    Object.defineProperties(picture.element, {
      naturalWidth: { value: 200 },
      naturalHeight: { value: 100 },
    })
    await picture.trigger('load')
    expect(wrapper.attributes('style')).toContain('aspect-ratio: 1.8')
    await wrapper.setProps({ frame: null })
    expect(mark().exists()).toBe(false)
  })
})
