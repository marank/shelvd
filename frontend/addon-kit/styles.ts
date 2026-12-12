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
 * An add-on's stylesheet loads after the app's and repeats classes the app has, so
 * unscoped its `.hidden` would beat the app's `md:flex` on the app's own pages. Each rule
 * is therefore tied to the elements of the add-on's own templates, which the build marks
 * with an attribute (`scopeAttribute`): `.hidden` becomes `.hidden:where([data-sa-x])`.
 * `:where()` keeps the specificity, so among themselves the rules order like Tailwind's.
 */
export function scopeAttribute(addon: string): string {
  return `data-sa-${addon.replace(/_/g, '-')}`
}

/** A part of a selector as lightningcss hands it to a visitor. */
export interface SelectorPart {
  type: string
  name?: string
  kind?: string
  selectors?: SelectorPart[][]
  [key: string]: unknown
}

/**
 * `selector` with the scope after the class that names the utility: the first class, also
 * inside a leading `:where(.space-y-4 > …)`. A selector without a class (`:root`, `*`) and
 * one that is scoped already stay as they are.
 */
export function scopeSelector(selector: SelectorPart[], attribute: string): SelectorPart[] {
  if (JSON.stringify(selector).includes(`"${attribute}"`)) return selector
  const scope: SelectorPart = {
    type: 'pseudo-class',
    kind: 'where',
    selectors: [[{ type: 'attribute', name: attribute }]],
  }
  const index = selector.findIndex((part) => part.type === 'class')
  if (index >= 0) return [...selector.slice(0, index + 1), scope, ...selector.slice(index + 1)]
  const first = selector[0]
  if (first?.type === 'pseudo-class' && first.selectors)
    return [
      { ...first, selectors: first.selectors.map((inner) => scopeSelector(inner, attribute)) },
      ...selector.slice(1),
    ]
  return selector
}

/** Vue's built-in components pass no attributes on; marking them only earns a warning. */
const BUILT_IN = new Set(['teleport', 'transition', 'transitiongroup', 'keepalive', 'suspense'])

/**
 * For Vue's template compiler (`nodeTransforms`): gives every element and component of the
 * add-on's templates the scope attribute. On a component it falls through to the root
 * element like `class` does, so classes handed to a kit component are scoped too.
 */
export function markElements(attribute: string) {
  return (node: {
    type: number
    tag?: string
    tagType?: number
    props?: unknown[]
    loc?: unknown
  }) => {
    if (node.type !== 1 || (node.tagType !== 0 && node.tagType !== 1)) return
    if (BUILT_IN.has((node.tag ?? '').replace(/-/g, '').toLowerCase())) return
    node.props?.push({
      type: 6,
      name: attribute,
      nameLoc: node.loc,
      value: undefined,
      loc: node.loc,
    })
  }
}
