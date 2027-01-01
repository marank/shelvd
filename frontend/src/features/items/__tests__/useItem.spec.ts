import { describe, expect, it } from 'vitest'
import { defineComponent } from 'vue'
import { keys } from '@/features/library/composables/queryKeys'
import { useItem, useItemMutations } from '@/features/items/composables/useItem'
import { makeItem, makeRelease } from '@/test/fixtures'
import { mockApi, renderComponent, settle } from '@/test/utils'

/** A component that only runs `run` in its setup, to use composables there. */
const host = (run: () => void) =>
  defineComponent({
    setup() {
      run()
      return () => null
    },
  })

const release = makeRelease({ id: 'rel-1' })
const item = makeItem({ id: 'item-1', release })

describe('item mutations', () => {
  it("drops a deleted copy's own query instead of refetching it", async () => {
    const calls = mockApi({
      'GET /api/libraries/lib-1/items/item-1': item,
      'DELETE /api/libraries/lib-1/items/item-1': { status: 204 },
    })
    let mutations!: ReturnType<typeof useItemMutations>
    const { queryClient } = await renderComponent(
      host(() => {
        useItem('lib-1', 'item-1')
        mutations = useItemMutations('lib-1')
      }),
    )
    expect(queryClient.getQueryData(keys.item('lib-1', 'item-1'))).toEqual(item)
    await mutations.remove.mutateAsync('item-1')
    await settle()
    expect(queryClient.getQueryData(keys.item('lib-1', 'item-1'))).toBeUndefined()
    expect(calls.filter((c) => c.method === 'GET' && c.path.endsWith('/item-1'))).toHaveLength(1)
  })
})
