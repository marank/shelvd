import type { Platform, Release } from '@/api/types'

/** What a platform's boxes share – a strip or corner with its logo, a graphic of its own –
 * around a game's general cover. A strip lies along a whole side and the picture begins
 * where the graphic's solid part ends; a corner lies on the picture. */
export type CoverFrame = NonNullable<Platform['frame']> & { name: string }
export type FramePosition = CoverFrame['position']

type Framed = Pick<Release, 'cover_from_game'> & {
  platform: Pick<Platform, 'name' | 'short_name' | 'frame'>
}

/** Only where a release has no box art of its own and shows the game's cover. */
export function coverFrame(release: Framed | null | undefined): CoverFrame | null {
  if (!release?.cover_from_game || !release.platform.frame) return null
  const { frame, short_name, name } = release.platform
  return { ...frame, name: short_name || name }
}

export const isCorner = (position: string) => position.includes('-')

/** Width / height of a cover in its frame. */
export function framedAspect(aspect: number, frame: CoverFrame | null | undefined): number {
  if (!frame || isCorner(frame.position)) return aspect
  const { position, solid } = frame
  return position === 'top' || position === 'bottom'
    ? 1 / (1 / aspect + solid / frame.aspect)
    : aspect + solid * frame.aspect
}

const percent = (share: number) => `${+(share * 100).toFixed(3)}%`

/** Where the graphic and the picture (of this width / height) lie in the framed cover. */
export function frameLayout(aspect: number, frame: CoverFrame) {
  const { position } = frame
  const whole = framedAspect(aspect, frame)
  const graphic: Record<string, string> = Object.fromEntries(
    position.split('-').map((side) => [side, '0']),
  )
  if (isCorner(position)) {
    const width = frame.size / 100
    graphic.width = percent(width)
    graphic.height = percent((width / frame.aspect) * whole)
    return { graphic, picture: { inset: '0' } }
  }
  const across = position === 'top' || position === 'bottom'
  const depth = across ? whole / frame.aspect : frame.aspect / whole
  graphic[across ? 'width' : 'height'] = '100%'
  graphic[across ? 'height' : 'width'] = percent(depth)
  return { graphic, picture: { inset: '0', [position]: percent(depth * frame.solid) } }
}
