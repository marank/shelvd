import { describe, expect, it } from 'vitest'
import { youtubeId } from '../youtube'

const ID = 'aB3_-xyz789'

describe('the id of a YouTube video', () => {
  it.each([
    ID,
    ` https://www.youtube.com/watch?v=${ID}&t=12s `,
    `m.youtube.com/watch?v=${ID}`,
    `https://youtu.be/${ID}?si=share`,
    `https://www.youtube.com/shorts/${ID}`,
    `https://www.youtube-nocookie.com/embed/${ID}`,
  ])('is found in %s', (text) => expect(youtubeId(text)).toBe(ID))

  it.each([
    '',
    'not an address',
    'https://youtu.be/',
    'https://www.youtube.com/feed',
    'https://www.youtube.com/watch?v=short',
    `https://youtube.com.example/watch?v=${ID}`,
  ])('is not made up for "%s"', (text) => expect(youtubeId(text)).toBe(''))
})
