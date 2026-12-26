import { describe, expect, it } from 'vitest'
import { gamesOf, onPlatform } from '../lib/games'
import { candidate, ps5, release, switchPlatform } from './fixtures'

const platforms = [switchPlatform, ps5]

describe('games of a search', () => {
  it("puts a source's offer to the catalog's game it is, without repeating a platform", () => {
    const games = gamesOf(
      [release()],
      [
        candidate({ work_id: 'w-1', platform_id: switchPlatform.id }),
        candidate({ work_id: 'w-1', platform_id: ps5.id, year: 2014 }),
      ],
      platforms,
      'mario',
    )
    expect(games).toHaveLength(1)
    expect(games[0]).toMatchObject({ workId: 'w-1', title: 'Mario Kart 8', year: 2014 })
    expect(games[0]!.options.map((o) => o.key)).toEqual(['release:r-1', 'w-1:p-ps5'])
  })

  it('keeps different games of the same title apart, the best match first', () => {
    const games = gamesOf(
      [release({ work_id: 'w-9', work_title: 'The Moon Garden' })],
      [
        candidate({ external_id: '1', title: 'Moon Garden 2' }),
        candidate({ external_id: '2', title: 'Moon Garden', year: 1993 }),
        candidate({ external_id: '3', title: 'Moon Garden', year: null }),
        candidate({ external_id: '4', title: 'Moon Garden', platform_id: 'unknown' }),
        candidate({ external_id: '5', title: 'Moon Garden', platform_id: null }),
      ],
      platforms,
      ' moon garden ',
    )
    expect(games.map((g) => [g.title, g.year])).toEqual([
      ['Moon Garden', 1993],
      ['Moon Garden', null],
      ['Moon Garden 2', 2023],
      ['The Moon Garden', 2017],
    ])
  })

  it('collects the releases of a game and narrows them to a platform', () => {
    const games = gamesOf(
      [
        release({ year: null, release_date: null }),
        release({ id: 'r-2', platform: ps5, first_release_date: '2014-05-30', cover_url: '/c' }),
      ],
      [],
      platforms,
      'kart',
    )
    expect(games[0]).toMatchObject({ year: 2014, cover: '/c' })
    expect(onPlatform(games, '')).toBe(games)
    expect(onPlatform(games, ps5.id)[0]!.options.map((o) => o.key)).toEqual(['release:r-2'])
    expect(onPlatform(games, 'other')).toEqual([])
  })
})
