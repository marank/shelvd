import type { Platform, Release } from '@/api/types'

/** The frame of a platform's boxes, drawn around a game's general cover: a strip above it
 * or a field in its corner, with the platform's logo or name. The picture stays as it is. */
export type CoverFrame = NonNullable<Platform['frame']> & { name: string }

/** The strip's height as a share of the cover's width. */
export const BAR = 0.13

type Framed = Pick<Release, 'cover_from_game'> & {
  platform: Pick<Platform, 'name' | 'short_name' | 'frame'>
}

/** Only where a release has no box art of its own and shows the game's cover. */
export function coverFrame(release: Framed | null | undefined): CoverFrame | null {
  if (!release?.cover_from_game || !release.platform.frame) return null
  const { frame, short_name, name } = release.platform
  return { ...frame, name: short_name || name }
}

/** Width / height of a cover with its frame: a strip makes it taller. */
export function framedAspect(aspect: number, frame: CoverFrame | null | undefined): number {
  return frame?.shape === 'bar' ? 1 / (1 / aspect + BAR) : aspect
}

/** Whether black or white reads on a colour like "#e60012". */
export function isLight(color: string): boolean {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16))
  return 0.299 * r + 0.587 * g + 0.114 * b > 160
}

/** A logo that would vanish on its frame is shown in white or black. */
export function logoFilter(frame: CoverFrame): string | undefined {
  const light = isLight(frame.color)
  if (light && ['white', 'light'].includes(frame.logo_tone)) return 'brightness(0)'
  if (!light && ['black', 'dark'].includes(frame.logo_tone)) return 'brightness(0) invert(1)'
  return undefined
}
