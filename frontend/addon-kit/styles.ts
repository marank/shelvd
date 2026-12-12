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

/**
 * Whether `css` could change the app's own pages: rules in the `utilities` layer, or in no
 * layer at all, beat the app's utilities once the add-on's stylesheet loads after the app's.
 */
export function overridesApp(css: string): boolean {
  let depth = 0
  let rest = css.replace(/\/\*[\s\S]*?\*\//g, '')
  for (;;) {
    const next = /[{}]/.exec(rest)
    if (!next) return false
    const head = rest.slice(0, next.index).trim()
    if (next[0] === '{') {
      if (depth === 0 && (!head.startsWith('@') || /^@layer\s+utilities\b/.test(head))) return true
      depth += 1
    } else depth -= 1
    rest = rest.slice(next.index + 1).replace(/^[^{}]*;/, '')
  }
}
