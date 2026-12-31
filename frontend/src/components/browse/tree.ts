import { sortEntries, type LocalSource, type Sort, type TreeNode } from './source'

/**
 * The entries inside one another, each level sorted by itself. `found` are those a search
 * left; what they lie in comes along, so one sees where they are.
 */
export function treeOf<T, K extends string>(
  source: LocalSource<T, K>,
  entries: readonly T[],
  found: readonly T[],
  sort: Sort<K>,
  isOpen: (id: string) => boolean,
): TreeNode<T>[] {
  const known = new Map(entries.map((entry) => [source.id(entry), entry]))
  const outer = (entry: T) => known.get(source.parent?.(entry) ?? '')
  const matches = new Set(found)
  const shown = new Set<T>()
  for (const entry of found)
    for (let at: T | undefined = entry; at && !shown.has(at); at = outer(at)) shown.add(at)

  const inside = new Map<T | undefined, T[]>()
  for (const entry of sortEntries(source, [...shown], sort)) {
    const siblings = inside.get(outer(entry))
    if (siblings) siblings.push(entry)
    else inside.set(outer(entry), [entry])
  }
  const nodes = (parent?: T): TreeNode<T>[] =>
    (inside.get(parent) ?? []).map((entry) => ({
      entry,
      open: isOpen(source.id(entry)),
      onTheWay: !matches.has(entry),
      children: nodes(entry),
    }))
  return nodes()
}

/** The ids of what can be folded in: everything with something in it. */
export const foldable = <T>(nodes: TreeNode<T>[], id: (entry: T) => string): string[] =>
  nodes.flatMap(({ entry, children }) =>
    children.length ? [id(entry), ...foldable(children, id)] : [],
  )
