/** A value kept in this browser; the fallback when there is none, it is malformed or
 * storage is blocked. */
export function stored<T>(key: string, fallback: T, valid: (value: unknown) => value is T): T {
  try {
    const raw = localStorage.getItem(key)
    if (raw !== null) {
      const value: unknown = JSON.parse(raw)
      if (valid(value)) return value
    }
  } catch {
    // blocked or malformed: use the default
  }
  return fallback
}

export function persist(key: string, value: unknown): void {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // not remembered, that's all
  }
}

export function forget(key: string): void {
  try {
    localStorage.removeItem(key)
  } catch {
    // blocked: there is nothing
  }
}
