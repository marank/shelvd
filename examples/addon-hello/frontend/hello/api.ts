import createClient from 'openapi-fetch'
import { csrfMiddleware, unauthorizedMiddleware } from '@shelvd/addon-kit'

export interface Greeting {
  id: string
  text: string
  created_at: string
}

/** The add-on's endpoints: shelvd's public schema doesn't know them. A bigger add-on
 * generates this from the schema instead (README). */
interface paths {
  '/api/hello': {
    get: { responses: { 200: { content: { 'application/json': Greeting[] } } } }
    post: {
      requestBody: { content: { 'application/json': { text: string } } }
      responses: { 201: { content: { 'application/json': Greeting } } }
    }
  }
}

/** Same session, CSRF and 401 handling as the app's own client. */
export const api = createClient<paths>({
  baseUrl: globalThis.location.origin,
  credentials: 'same-origin',
  fetch: (request) => globalThis.fetch(request),
})
api.use(csrfMiddleware, unauthorizedMiddleware)
