import { describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { useRelease } from '@/features/items/composables/useItem'
import { useWorkCover } from '@/features/works/composables/useWork'
import { makeRelease } from '@/test/fixtures'
import { mockApi, renderComponent } from '@/test/utils'

describe('work mutations', () => {
  it("refetch the game's releases (they carry its title and cover)", async () => {
    const calls = mockApi({
      'GET /api/catalog/releases/rel-1': makeRelease({ id: 'rel-1' }),
      'DELETE /api/catalog/works/work-1/cover': { status: 204 },
    })
    let cover!: ReturnType<typeof useWorkCover>
    const Host = defineComponent({
      setup() {
        useRelease('rel-1')
        cover = useWorkCover('work-1')
        return () => null
      },
    })
    await renderComponent(Host)
    const reads = () => calls.filter((c) => c.method === 'GET' && c.path.endsWith('/rel-1'))
    expect(reads()).toHaveLength(1)
    await cover.remove.mutateAsync()
    await vi.waitFor(() => expect(reads()).toHaveLength(2))
  })
})
