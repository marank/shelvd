import { computed, toValue, type MaybeRefOrGetter } from 'vue'
import { useUiStore } from '@/stores/ui'

/** Which sections of a list are folded in, as long as the tab is open. `list` names the list
 * and what it is split by, `keys` its sections. */
export function useCollapsed(
  list: MaybeRefOrGetter<string>,
  keys: MaybeRefOrGetter<readonly string[]>,
) {
  const ui = useUiStore()
  const collapsed = computed(() => new Set(ui.collapsed[toValue(list)] ?? []))
  function set(next: readonly string[]) {
    const lists = { ...ui.collapsed }
    if (next.length) lists[toValue(list)] = [...next]
    else delete lists[toValue(list)]
    ui.collapsed = lists
  }
  /** Whether all are folded in; null if there is nothing to fold. */
  const all = computed(() => {
    const known = toValue(keys)
    return known.length > 1 ? known.every((key) => collapsed.value.has(key)) : null
  })
  return {
    all,
    isOpen: (key: string) => !collapsed.value.has(key),
    toggle: (key: string) => {
      const next = new Set(collapsed.value)
      if (!next.delete(key)) next.add(key)
      set([...next])
    },
    toggleAll: () => set(all.value ? [] : toValue(keys)),
  }
}
