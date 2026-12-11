/**
 * A packaged add-on doesn't bundle the modules it shares with the app (src/addon-kit/
 * shared.ts): its compiled code reads them from the registry the app fills before loading
 * it. Browsers can't resolve `import … from 'vue'` on their own, and an import map would
 * need an inline script, which shelvd's CSP forbids – so the imports are rewritten.
 */

interface Named {
  type: string
  name?: string
  value?: unknown
}

interface Specifier {
  type: string
  local: { name: string }
  imported?: Named
}

interface Statement {
  type: string
  start: number
  end: number
  source?: { value?: unknown } | null
  specifiers?: Specifier[]
}

export type Parse = (code: string) => { body: unknown[] }

const key = (node: Named): string => (node.type === 'Identifier' ? node.name! : String(node.value))

/** The name a specifier imports: an export's name, `default`, or `*` for the namespace. */
function importedName(specifier: Specifier): string {
  if (specifier.type === 'ImportNamespaceSpecifier') return '*'
  return specifier.type === 'ImportDefaultSpecifier' ? 'default' : key(specifier.imported!)
}

function declarations(specifiers: Specifier[], module: string): string {
  const named: string[] = []
  const lines: string[] = []
  for (const specifier of specifiers) {
    const local = specifier.local.name
    const imported = importedName(specifier)
    if (imported === '*') lines.push(`const ${local} = ${module};`)
    else named.push(imported === local ? local : `${JSON.stringify(imported)}: ${local}`)
  }
  if (named.length) lines.push(`const { ${named.join(', ')} } = ${module};`)
  return lines.join('\n')
}

/**
 * `code` with every import of a shared module turned into a read from the registry, or
 * null when it has none. Importing a name a module doesn't share is an error. Re-exporting a shared module or importing it dynamically is an
 * error: nothing an add-on needs, and not something a rewrite could keep correct.
 */
export function useShared(
  code: string,
  modules: readonly string[],
  registry: string,
  parse: Parse,
  /** Modules shared only in part: the names an add-on may import from them. */
  partial: Partial<Record<string, readonly string[]>> = {},
): string | null {
  const shared = (source: Statement['source']): string | null =>
    typeof source?.value === 'string' && modules.includes(source.value) ? source.value : null
  for (const name of modules) {
    if (code.includes(`import(${JSON.stringify(name)})`) || code.includes(`import('${name}')`)) {
      throw new Error(`"${name}" is shared with the app and can't be imported dynamically.`)
    }
  }
  let result = code
  let changed = false
  for (const node of (parse(code).body as Statement[]).toReversed()) {
    const name = shared(node.source)
    if (name === null) continue
    if (node.type !== 'ImportDeclaration') {
      throw new Error(`"${name}" is shared with the app and can't be re-exported.`)
    }
    const specifiers = node.specifiers ?? []
    const missing = specifiers.map(importedName).filter((n) => partial[name]?.includes(n) === false)
    if (missing.length) {
      throw new Error(
        `"${name}" is shared with the app only in part, without: ${missing.join(', ')}. ` +
          'Add the names to the kit (src/addon-kit/shared.ts) if add-ons should have them.',
      )
    }
    const module = `globalThis.${registry}[${JSON.stringify(name)}]`
    const replacement = declarations(specifiers, module)
    result = result.slice(0, node.start) + replacement + result.slice(node.end)
    changed = true
  }
  return changed ? result : null
}
