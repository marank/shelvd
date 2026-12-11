import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'
import { KIT_VERSION } from '@shelvd/addon-kit'
import { addons, type Addon } from '@/addons'
import { loadAddons, packageProblem, resetAddonLoader, type AddonPackage } from '@/addons/loader'
import { shared } from '@/addon-kit/registry'
import { REGISTRY, SHARED_MODULES } from '@/addon-kit/shared'
import { i18n, loadLocale } from '@/i18n'
import { installAddonLoader } from '@/router'
import { useAuthStore } from '@/stores/auth'
import { mockApi, testUser } from '@/test/utils'

const Page = defineComponent({ render: () => h('p', 'page') })

function pkg(over: Partial<AddonPackage> = {}): AddonPackage {
  const name = over.name ?? 'demo'
  return {
    name,
    version: '1.0.0',
    kit: KIT_VERSION,
    requires: '>=0.1',
    loaded: true,
    problem: '',
    entry: `/api/addons/${name}/web/index.js`,
    styles: `/api/addons/${name}/web/style.css`,
    ...over,
  }
}

const demo: Addon = {
  routes: [{ path: '/demo', name: 'demo', component: Page }],
  messages: { en: { demo: { title: 'Demo page' } }, de: { demo: { title: 'Demoseite' } } },
}

function makeRouter(): Router {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'home', component: Page },
      { path: '/:rest(.*)*', name: 'not-found', component: Page },
    ],
  })
}

describe('packaged add-ons', () => {
  let before: Addon[] = []
  beforeEach(() => {
    before = [...addons]
    resetAddonLoader()
    setActivePinia(createPinia())
  })
  afterEach(() => {
    addons.splice(0, addons.length, ...before)
    document.head.querySelectorAll('link[rel="stylesheet"]').forEach((link) => link.remove())
    delete (globalThis as Record<string, unknown>)[REGISTRY]
    vi.restoreAllMocks()
  })

  it('are loaded once, with routes, styles and texts', async () => {
    await loadLocale('en')
    const calls = mockApi({ 'GET /api/addons': [pkg()] })
    const router = makeRouter()
    const importModule = vi.fn<(url: string) => Promise<{ default?: Addon }>>(() =>
      Promise.resolve({ default: demo }),
    )

    await expect(loadAddons(router, { importModule })).resolves.toBe(true)

    expect(importModule).toHaveBeenCalledWith('/api/addons/demo/web/index.js')
    expect(addons).toContain(demo)
    expect(router.hasRoute('demo')).toBe(true)
    expect(document.head.querySelector('link[rel="stylesheet"]')?.getAttribute('href')).toBe(
      '/api/addons/demo/web/style.css',
    )
    expect(i18n.global.t('demo.title', {}, { locale: 'en' })).toBe('Demo page')
    // A language loaded later gets the add-on's texts too.
    await loadLocale('de')
    expect(i18n.global.t('demo.title', {}, { locale: 'de' })).toBe('Demoseite')
    // The shared modules are where the package's code reads them.
    expect((globalThis as Record<string, unknown>)[REGISTRY]).toBe(shared)

    await expect(loadAddons(router, { importModule })).resolves.toBe(false)
    expect(calls).toHaveLength(1)
  })

  it('leave out what does not fit or fails, and keep the rest', async () => {
    const error = vi.spyOn(console, 'error').mockImplementation(() => undefined)
    mockApi({
      'GET /api/addons': [
        pkg({ name: 'old', kit: KIT_VERSION + 1 }),
        pkg({ name: 'off', loaded: false, problem: 'version', entry: null, styles: null }),
        pkg({ name: 'backend', entry: null, styles: null, kit: null }),
        pkg({ name: 'broken' }),
        pkg({ name: 'empty' }),
        pkg({ name: 'fine', styles: null }),
      ],
    })
    const router = makeRouter()
    const importModule = vi.fn<(url: string) => Promise<{ default?: Addon }>>((url) => {
      if (url.includes('/broken/')) return Promise.reject(new Error('syntax error'))
      return Promise.resolve(url.includes('/empty/') ? {} : { default: demo })
    })

    await expect(loadAddons(router, { importModule, prepare: async () => {} })).resolves.toBe(true)

    expect(importModule.mock.calls.map(([url]) => url)).toEqual([
      '/api/addons/broken/web/index.js',
      '/api/addons/empty/web/index.js',
      '/api/addons/fine/web/index.js',
    ])
    expect(error).toHaveBeenCalledTimes(2)
    expect(addons.filter((addon) => addon === demo)).toHaveLength(1)
    expect(document.head.querySelector('link[rel="stylesheet"]')).toBeNull()
  })

  it('need nothing when the server has none', async () => {
    mockApi({ 'GET /api/addons': [] })
    const prepare = vi.fn<() => Promise<void>>(() => Promise.resolve())
    await expect(loadAddons(makeRouter(), { prepare })).resolves.toBe(false)
    expect(prepare).not.toHaveBeenCalled()
  })

  it('are tried again when the list could not be read', async () => {
    const calls = mockApi({ 'GET /api/addons': { status: 500, body: { detail: 'down' } } })
    const router = makeRouter()
    await expect(loadAddons(router)).resolves.toBe(false)
    vi.stubGlobal('fetch', () => Promise.reject(new Error('offline')))
    await expect(loadAddons(router)).resolves.toBe(false)
    expect(calls).toHaveLength(1)
    expect(addons).toEqual(before)
  })

  it('name why a package is left out', () => {
    expect(packageProblem(pkg())).toBe('')
    expect(packageProblem(pkg({ kit: KIT_VERSION + 1 }))).toBe('kit')
    expect(packageProblem(pkg({ loaded: false, problem: 'manifest' }))).toBe('manifest')
    // No frontend: the kit doesn't matter.
    expect(packageProblem(pkg({ entry: null, kit: null }))).toBe('')
  })

  it('share exactly the modules the package build leaves out', () => {
    expect(Object.keys(shared).sort()).toEqual([...SHARED_MODULES].sort())
  })
})

describe('the router', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('loads add-ons for a signed-in user and looks the page up again', async () => {
    useAuthStore().user = testUser
    const router = makeRouter()
    let first = true
    const load = vi.fn<(target: Router) => Promise<boolean>>((target) => {
      if (!first) return Promise.resolve(false)
      first = false
      target.addRoute({ path: '/demo', name: 'demo', component: Page })
      return Promise.resolve(true)
    })
    installAddonLoader(router, load)
    await router.push('/demo')
    expect(router.currentRoute.value.name).toBe('demo')
    expect(load).toHaveBeenCalledTimes(2)
  })

  it('loads nothing before sign-in', async () => {
    const router = makeRouter()
    const load = vi.fn<(target: Router) => Promise<boolean>>(() => Promise.resolve(true))
    installAddonLoader(router, load)
    await router.push('/demo')
    expect(router.currentRoute.value.name).toBe('not-found')
    expect(load).not.toHaveBeenCalled()
  })
})
