import './assets/main.css'

import { VueQueryPlugin, QueryClient } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import { loadAddons } from './addons/loader'
import { ensureCsrf } from './api/csrf'
import { setApiLanguage, setUnauthorizedHandler } from './api/client'
import App from './App.vue'
import { i18n, loadLocale } from './i18n'
import { followViewport, noFocusZoom } from './lib/viewport'
import router from './router'
import { useAuthStore } from './stores/auth'
import { useUiStore } from './stores/ui'

const app = createApp(App)
const pinia = createPinia()
const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, retry: 1, refetchOnWindowFocus: false } },
})
app.use(pinia)
app.use(i18n)
app.use(VueQueryPlugin, { queryClient })

setApiLanguage(i18n.global.locale.value)
document.documentElement.lang = i18n.global.locale.value
useUiStore().apply()
followViewport()
noFocusZoom()

const auth = useAuthStore()
setUnauthorizedHandler(() => {
  auth.clear()
  queryClient.clear()
  const current = router.currentRoute.value
  if (!current.meta.public) void router.push({ name: 'login', query: { next: current.fullPath } })
})

// The browser may bring a page back as it was, even after signing out.
window.addEventListener('pageshow', (event) => {
  if (event.persisted && !auth.user) window.location.reload()
})

await Promise.all([loadLocale(i18n.global.locale.value), ensureCsrf()])
await auth.fetchMe().catch(() => null)
// Before the first page: the sidebar and the pages read the add-ons when they are set up.
if (auth.user) await loadAddons(router)
app.use(router)
app.mount('#app')
