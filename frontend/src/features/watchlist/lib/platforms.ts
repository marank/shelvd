import type { Release, Tracking } from '@/api/types'

/** The platforms of an entry, each once: two editions for one platform are one badge. */
export function platformsOf({ releases }: Pick<Tracking, 'releases'>) {
  return [...new Map(releases.map((r) => [r.platform.id, r.platform])).values()]
}

/** A release where one of several is picked: the platform, and what tells it apart if
 * another one is for the same. */
export function versionName(release: Release, among: Release[], region: string): string {
  const twice = among.filter((r) => r.platform.id === release.platform.id).length > 1
  return twice
    ? [release.platform.name, region, release.edition].filter(Boolean).join(' · ')
    : release.platform.name
}
