/**
 * Packaged add-ons: mounted on the server next to the published image (GET /api/addons),
 * loaded here once somebody is signed in. One that doesn't fit this app's kit or fails to
 * load is left out; the app works without it.
 */
import type { Router } from 'vue-router'
import { api } from '@/api/client'
import type { components } from '@/api/schema'
import { KIT_VERSION } from '@/addon-kit/shared'
import { addMessages } from '@/i18n'
import { addons, type Addon } from './index'

export type AddonPackage = components['schemas']['AddonOut']

/** Why the server or this app leaves a package out; '' when it runs. */
export function packageProblem(addon: AddonPackage): string {
  if (!addon.loaded) return addon.problem
  return addon.entry && addon.kit !== KIT_VERSION ? 'kit' : ''
}

type ImportModule = (url: string) => Promise<{ default?: Addon }>

interface Options {
  importModule?: ImportModule
  /** Puts the shared modules where a package's code reads them (addon-kit/registry.ts). */
  prepare?: () => Promise<void>
}

const importFromServer: ImportModule = (url) => import(/* @vite-ignore */ url)

async function installRegistry(): Promise<void> {
  const registry = await import('@/addon-kit/registry')
  registry.installRegistry()
}

let loaded = false

/** For tests: forget that the packages were loaded. */
export function resetAddonLoader(): void {
  loaded = false
}

function addStyles(href: string): void {
  const link = document.createElement('link')
  link.rel = 'stylesheet'
  link.href = href
  document.head.append(link)
}

function plugIn(addon: Addon, router: Router): void {
  addons.push(addon)
  for (const route of addon.routes ?? []) router.addRoute(route)
  if (addon.messages) addMessages(addon.messages)
}

/**
 * Loads the server's packaged add-ons once; true when it added any (their routes are new
 * to the router then). A list that can't be read is tried again with the next page.
 */
export async function loadAddons(
  router: Router,
  { importModule = importFromServer, prepare = installRegistry }: Options = {},
): Promise<boolean> {
  if (loaded) return false
  const { data } = await api.GET('/api/addons').catch(() => ({ data: undefined }))
  if (!data) return false
  loaded = true
  const fitting = data.filter((addon) => addon.entry && !packageProblem(addon))
  if (!fitting.length) return false
  await prepare()
  let added = false
  for (const { name, entry, styles } of fitting) {
    try {
      const addon = (await importModule(entry!)).default
      if (!addon) throw new Error('no default export')
      plugIn(addon, router)
      if (styles) addStyles(styles)
      added = true
    } catch (error) {
      console.error(`Add-on "${name}" could not be loaded and is left out.`, error)
    }
  }
  return added
}
