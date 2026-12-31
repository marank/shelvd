import { ApiError } from './errors'

/** Between two attempts to reach the server. */
const PAUSE = 2000
/** How often a query asks again while the server is away: about a minute. */
const PATIENCE = 30

/** Fails while the server is being restarted (nginx answers 502 then), so that isn't taken
 * for an answer. */
export function ensureThere(response: Response): void {
  if (response.status >= 500) throw new ApiError(response.status, response.statusText)
}

/** Asks until the server answers; `onAway` is called once if it doesn't at first. */
export async function whenThere<T>(ask: () => Promise<T>, onAway?: () => void): Promise<T> {
  for (let first = true; ; first = false) {
    try {
      return await ask()
    } catch {
      if (first) onAway?.()
      await new Promise((resolve) => setTimeout(resolve, PAUSE))
    }
  }
}

/** Resolves once the server is up. */
export const serverUp = () => whenThere(async () => ensureThere(await fetch('/api/health')))

/** No server behind nginx, or none at all (each browser words that differently). */
const isAway = (error: Error) =>
  error instanceof ApiError
    ? [502, 503, 504].includes(error.status)
    : error instanceof TypeError && /fetch|network|load failed/i.test(error.message)

/** For queries: patient while the server is away, else one more try. */
export const retry = (count: number, error: Error) => count < (isAway(error) ? PATIENCE : 1)
export const retryDelay = (_count: number, error: Error) => (isAway(error) ? PAUSE : 1000)
