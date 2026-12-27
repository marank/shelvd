/** Videos on YouTube are known by the id in their address. */
const ID = /^[A-Za-z0-9_-]{11}$/

/** The id in an address somebody pasted (or the id itself); '' if there is none. */
export function youtubeId(text: string): string {
  const typed = text.trim()
  if (ID.test(typed)) return typed
  let url: URL
  try {
    url = new URL(typed.includes('://') ? typed : `https://${typed}`)
  } catch {
    return ''
  }
  const host = url.hostname.replace(/^(www|m|music)\./, '')
  let id: string | null | undefined
  if (host === 'youtu.be') id = url.pathname.split('/')[1]
  else if (host === 'youtube.com' || host === 'youtube-nocookie.com')
    id = url.searchParams.get('v') ?? /^\/(?:embed|shorts|live)\/([^/]+)/.exec(url.pathname)?.[1]
  return id && ID.test(id) ? id : ''
}

/** The player, without cookies until something is played. */
export const playerUrl = (id: string) =>
  `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0`
/** A video's still, through our server: YouTube isn't asked by the browser. */
export const stillUrl = (videoId: string) => `/api/catalog/videos/${videoId}/image`
