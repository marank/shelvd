/**
 * The sample add-on: one page with a sidebar link. Everything of shelvd comes from
 * `@shelvd/addon-kit`; the page itself loads only when it is opened.
 */
import { Hand } from '@lucide/vue'
import type { Addon } from '@shelvd/addon-kit'
import routes from './routes'

export default {
  routes,
  nav: [{ route: 'hello', label: 'hello.nav', icon: Hand, testid: 'nav-hello' }],
} satisfies Addon
