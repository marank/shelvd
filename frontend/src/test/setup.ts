import { Blob as NodeBlob, File as NodeFile } from 'node:buffer'
import { afterEach, vi } from 'vitest'
import { LOCALES, loadLocale } from '@/i18n'
import { cleanup } from './utils'

// Tests switch the language synchronously, so both are loaded up front.
await Promise.all(LOCALES.map(loadLocale))

// Requests are Node's in tests, so the files and forms in them have to be Node's too, as
// a browser has them all from one place: Node can't read the ones jsdom brings.
const nodeForm = await new Response(new URLSearchParams()).formData()
for (const [name, value] of Object.entries({
  Blob: NodeBlob,
  File: NodeFile,
  FormData: nodeForm.constructor,
}))
  // Defined, not assigned: Vitest passes an assignment on to jsdom's window.
  Object.defineProperty(globalThis, name, { value, configurable: true, writable: true })

// jsdom lacks a few browser APIs that Reka UI / VueUse touch.
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
if (!(globalThis as Partial<typeof globalThis>).ResizeObserver)
  globalThis.ResizeObserver = ResizeObserverStub
if (!(globalThis as Partial<typeof globalThis>).IntersectionObserver)
  globalThis.IntersectionObserver = ResizeObserverStub as unknown as typeof IntersectionObserver
/** Adds what jsdom lacks; leaves what it has. */
function stubElementMethod(name: keyof Element, value: () => unknown) {
  if (!(Element.prototype as Partial<Element>)[name])
    Object.defineProperty(Element.prototype, name, { value, configurable: true, writable: true })
}
stubElementMethod('scrollIntoView', () => {})
stubElementMethod('getAnimations', () => [])

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  document.body.innerHTML = ''
  document.cookie.split('; ').forEach((c) => {
    document.cookie = `${c.split('=')[0]}=; expires=Thu, 01 Jan 1970 00:00:00 GMT`
  })
  try {
    localStorage.clear()
  } catch {
    // ignore
  }
})
