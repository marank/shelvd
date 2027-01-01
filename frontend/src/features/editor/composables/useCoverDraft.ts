import { onScopeDispose, shallowRef } from 'vue'
import { coverPreview } from '@/features/integrations/composables/useFacts'

/** A new cover that isn't saved yet: a file, or one the cover search found. */
interface CoverDraft {
  url: string
  file?: File
  token?: string
}

/** The covers changed in the editor, by the id of what they belong to; null = it goes.
 * They reach the server with everything else when it is saved. */
export function useCoverDraft() {
  const drafts = shallowRef<Record<string, CoverDraft | null>>({})
  const release = (draft?: CoverDraft | null) => {
    if (draft?.file) URL.revokeObjectURL(draft.url)
  }
  function drop(id: string) {
    const { [id]: gone, ...rest } = drafts.value
    release(gone)
    drafts.value = rest
  }
  function put(id: string, draft: CoverDraft | null) {
    release(drafts.value[id])
    drafts.value = { ...drafts.value, [id]: draft }
  }
  function clear() {
    Object.values(drafts.value).forEach(release)
    drafts.value = {}
  }
  onScopeDispose(clear)

  return {
    /** undefined = unchanged. */
    of: (id: string) => drafts.value[id],
    has: (id: string) => id in drafts.value,
    putFile: (id: string, file: File) => put(id, { url: URL.createObjectURL(file), file }),
    putToken: (id: string, token: string) => put(id, { url: coverPreview(token), token }),
    remove: (id: string) => put(id, null),
    drop,
    clear,
    /** As the editor's API takes it; a file goes along under the entry's id. */
    body(id: string) {
      const draft = drafts.value[id]
      if (!draft) return null
      return draft.token ? { token: draft.token } : { upload: id }
    },
    file: (id: string) => drafts.value[id]?.file,
  }
}
export type CoverDrafts = ReturnType<typeof useCoverDraft>
