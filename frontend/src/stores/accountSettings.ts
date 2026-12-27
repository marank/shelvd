import { ref, watch, type Ref } from 'vue'
import { api } from '@/api/client'
import type { Preferences, User } from '@/api/types'
import { forget, persist, stored } from '@/lib/storage'

const DELAY = 500
type Value<K extends keyof Preferences> = NonNullable<Preferences[K]>

/**
 * Settings kept with the person's account, the same on every device: they come with the
 * signed-in person and what changes is sent a moment later. Until 2026 they were in the
 * browser; what is still found there is taken along once.
 */
export function accountSettings(user: () => User | null) {
  let pending: Preferences = {}
  let timer: ReturnType<typeof setTimeout> | undefined
  let sending = Promise.resolve()
  let restoring = false
  const restorers: ((kept: Preferences) => void)[] = []
  const oldKeys: string[] = []

  function keep(changes: Preferences) {
    Object.assign(pending, changes)
    clearTimeout(timer)
    timer = setTimeout(() => void save(), DELAY)
  }

  /** One setting. `oldKey` is where the browser had it; null = never there. */
  function setting<K extends keyof Preferences>(
    name: K,
    fallback: () => Value<K>,
    oldKey: string | null,
    valid: (value: unknown) => value is Value<K>,
  ): Ref<Value<K>> {
    const value = ref(fallback()) as Ref<Value<K>>
    if (oldKey) oldKeys.push(oldKey)
    restorers.push((kept) => {
      const old = oldKey ? stored<Value<K> | null>(oldKey, null, valid) : null
      const known = kept[name] as Value<K> | null | undefined
      value.value = known ?? old ?? fallback()
      if (known == null && old !== null) keep({ [name]: old })
    })
    watch(value, (now) => !restoring && user() && keep({ [name]: now }), {
      deep: true,
      flush: 'sync',
    })
    return value
  }

  /** A setting each device keeps in its browser. One that has none yet starts with what the
   * account knows. */
  function device<K extends keyof Preferences>(
    name: K,
    key: string,
    fallback: Value<K>,
    valid: (value: unknown) => value is Value<K>,
  ): Ref<Value<K>> {
    const own = () => stored<Value<K> | null>(key, null, valid)
    const value = ref(own() ?? fallback) as Ref<Value<K>>
    restorers.push((kept) => {
      value.value = own() ?? (kept[name] as Value<K> | null | undefined) ?? fallback
    })
    watch(value, (now) => persist(key, now), { flush: 'sync' })
    return value
  }

  /** Sends what has changed. Without a connection it goes along with the next change. */
  function save(keepalive = false): Promise<void> {
    clearTimeout(timer)
    const id = user()?.id
    const changes = pending
    if (!id || !Object.keys(changes).length) return sending
    pending = {}
    const send = async () => {
      try {
        const { response } = await api.PATCH('/api/account/preferences', {
          body: changes,
          keepalive,
        })
        if (response.ok) oldKeys.forEach(forget)
      } catch {
        if (user()?.id === id) pending = { ...changes, ...pending }
      }
    }
    // One after another, so an older value never arrives last.
    sending = keepalive ? send() : sending.then(send)
    return sending
  }

  /** Call once all settings are declared. */
  function follow() {
    watch(
      () => user()?.id,
      (id) => {
        clearTimeout(timer)
        pending = {}
        if (!id) return
        restoring = true
        restorers.forEach((restore) => restore(user()?.preferences ?? {}))
        restoring = false
        if (!Object.keys(pending).length) oldKeys.forEach(forget)
      },
      { immediate: true, flush: 'sync' },
    )
    window.addEventListener('pagehide', () => void save(true))
  }

  return { setting, device, follow, save }
}
