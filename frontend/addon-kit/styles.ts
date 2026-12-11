/**
 * An add-on's stylesheet is built against the app's (`@reference`), so it repeats nothing
 * of it. One gap remains: Tailwind writes a theme variable (`--color-emerald-600`) only
 * into the stylesheet that uses it, and the app's stylesheet has only those the app uses.
 * The ones an add-on uses beyond that are added to its own stylesheet here.
 */

const DEFINITION = /(--[\w-]+)\s*:\s*([^;{}]+);/g
const USE = /var\(\s*(--[\w-]+)/g

function definitions(css: string): Map<string, string> {
  return new Map([...css.matchAll(DEFINITION)].map((m) => [m[1] ?? '', (m[2] ?? '').trim()]))
}

/**
 * `css` plus the variables of Tailwind's default `theme` it uses but doesn't define.
 * Variables the `app` stylesheets set themselves are left to the app.
 */
export function withThemeVariables(css: string, theme: string, app: string): string {
  const defaults = definitions(theme)
  const taken = new Set([...definitions(css).keys(), ...definitions(app).keys()])
  const added = new Map<string, string>()
  const uses = (text: string): string[] => [...text.matchAll(USE)].map((m) => m[1] ?? '')
  const pending = uses(css)
  while (pending.length) {
    const name = pending.pop() ?? ''
    const value = defaults.get(name)
    // `--theme(…)` values are Tailwind's own syntax and only mean something to its compiler.
    if (value === undefined || taken.has(name) || added.has(name) || value.includes('--theme('))
      continue
    added.set(name, value)
    pending.push(...uses(value))
  }
  if (!added.size) return css
  const lines = [...added].sort(([a], [b]) => a.localeCompare(b)).map(([n, v]) => `${n}:${v}`)
  return `${css}\n@layer theme{:root,:host{${lines.join(';')}}}\n`
}
