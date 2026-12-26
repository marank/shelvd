import type { Candidate, Platform, Release } from '@/api/types'

/** One way to add a game: a release of our catalog, or one a source offers. */
export interface GameOption {
  key: string
  platform: Platform
  title: string
  cover: string | null
  source: { release: Release } | { candidate: Candidate }
}

/** A game as the search lists it, with everything it can be added as. */
export interface Game {
  key: string
  workId: string | null
  title: string
  year: number | null
  cover: string | null
  options: GameOption[]
}

export function releaseOption(release: Release): GameOption {
  return {
    key: `release:${release.id}`,
    platform: release.platform,
    title: release.title,
    cover: release.cover_url,
    source: { release },
  }
}

const yearOf = (date: string | null) => (date ? Number(date.slice(0, 4)) : null)
const earliest = (a: number | null, b: number | null) =>
  a === null ? b : b === null ? a : Math.min(a, b)

/**
 * The catalog's releases and the sources' offers as one list of games. They belong together
 * when the source's entry is the catalog's game (`work_id`) – never by title alone, since
 * different games share one. A platform the catalog has the game on isn't offered twice.
 */
export function gamesOf(
  releases: Release[],
  candidates: Candidate[],
  platforms: Platform[],
  query: string,
): Game[] {
  const games = new Map<string, Game>()
  for (const release of releases) {
    const year = yearOf(release.first_release_date) ?? release.year
    const game = games.get(release.work_id)
    if (game) {
      game.year = earliest(game.year, year)
      game.cover ??= release.cover_url
      game.options.push(releaseOption(release))
    } else {
      games.set(release.work_id, {
        key: release.work_id,
        workId: release.work_id,
        title: release.work_title,
        year,
        cover: release.cover_url,
        options: [releaseOption(release)],
      })
    }
  }
  for (const candidate of candidates) {
    const platform = platforms.find((p) => p.id === candidate.platform_id)
    if (!platform) continue
    const key = candidate.work_id ?? `${candidate.provider}:${candidate.external_id}`
    const cover = candidate.cover_url || null
    const game = games.get(key) ?? {
      key,
      workId: candidate.work_id,
      title: candidate.title,
      year: null,
      cover,
      options: [],
    }
    games.set(key, game)
    game.year = earliest(game.year, candidate.year)
    game.cover ??= cover
    if (game.options.some((o) => o.platform.id === platform.id)) continue
    game.options.push({
      key: `${key}:${platform.id}`,
      platform,
      title: candidate.title,
      cover,
      source: { candidate },
    })
  }
  const wanted = query.trim().toLowerCase()
  const rank = (game: Game) => {
    const title = game.title.toLowerCase()
    return title === wanted ? 0 : title.startsWith(wanted) ? 1 : 2
  }
  return [...games.values()].sort((a, b) => rank(a) - rank(b))
}

/** Only what is on this platform ('' = any). */
export function onPlatform(games: Game[], platformId: string): Game[] {
  if (!platformId) return games
  return games
    .map((game) => ({
      ...game,
      options: game.options.filter((o) => o.platform.id === platformId),
    }))
    .filter((game) => game.options.length)
}
