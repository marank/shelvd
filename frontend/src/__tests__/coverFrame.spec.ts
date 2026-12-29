import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import type { Release } from '@/api/types'
import CoverImage from '@/components/app/CoverImage.vue'
import { coverFrame, framedAspect, logoFilter, type CoverFrame } from '@/lib/coverFrame'

const frame: CoverFrame = {
  shape: 'bar',
  color: '#ffffff',
  logo_url: null,
  logo_tone: '',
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

  it('make room for the strip instead of covering the picture', () => {
    expect(framedAspect(0.75, frame)).toBeCloseTo(0.683, 3)
    expect(framedAspect(0.75, { ...frame, shape: 'corner' })).toBe(0.75)
    expect(framedAspect(0.75, null)).toBe(0.75)
  })

  it('turn a logo white or black where it would vanish', () => {
    const filter = (color: string, logo_tone: string) => logoFilter({ ...frame, color, logo_tone })
    expect(filter('#003791', 'black')).toBe('brightness(0) invert(1)')
    expect(filter('#ffffff', 'white')).toBe('brightness(0)')
    expect(filter('#ffffff', 'black')).toBeUndefined()
    expect(filter('#000000', '')).toBeUndefined()
  })

  it('carry the logo, else the name', async () => {
    const wrapper = mount(CoverImage, {
      props: { src: '/art.jpg', title: 'Celeste', aspect: 0.75, frame },
    })
    const mark = () => wrapper.find('[data-testid="cover-frame"]')
    expect(mark().text()).toBe('PS5')
    expect(wrapper.attributes('style')).toContain('aspect-ratio: 0.68')
    await wrapper.setProps({ frame: { ...frame, shape: 'corner', logo_url: '/logo.svg' } })
    expect(mark().attributes('data-frame')).toBe('corner')
    expect(mark().find('img').attributes('src')).toBe('/logo.svg')
    await wrapper.setProps({ frame: null })
    expect(mark().exists()).toBe(false)
  })
})
