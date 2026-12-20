import { computed, ref } from 'vue'
import { api } from '@/api/client'
import { ApiError, unwrap } from '@/api/errors'
import type { AssistantGame } from '@/api/types'
import { useProviders } from '@/features/library/composables/useReference'

/** Whether an admin has set up a model for the assistant (the MCP way in is not one). */
export function useAssistantAvailable() {
  const providers = useProviders()
  return computed(() =>
    (providers.data.value ?? []).some(
      (p) => p.kind === 'assistant' && p.name !== 'mcp' && p.enabled,
    ),
  )
}

interface ChatMessage {
  role: 'user' | 'assistant'
  text: string
  games: AssistantGame[]
}

// One conversation for the whole app, in memory only: it survives closing the panel and
// moving between pages, not a reload. Nothing of it is stored on the server.
const messages = ref<ChatMessage[]>([])
const pending = ref(false)
/** Why the last question got no answer: the server's words, '' if it gave none. */
const failure = ref<string | null>(null)
const remaining = ref<number | null>(null)
const libraryOf = ref('')
/** Sent along with each question; older turns fall away. */
const KEPT = 12

export function useAssistantChat() {
  function reset() {
    messages.value = []
    failure.value = null
  }

  async function ask(libraryId: string, question: string) {
    const text = question.trim()
    if (!text || pending.value || !libraryId) return
    // Another library is another shelf: what was said about the last one doesn't apply.
    if (libraryOf.value !== libraryId) reset()
    libraryOf.value = libraryId
    failure.value = null
    messages.value = [...messages.value, { role: 'user', text, games: [] }]
    pending.value = true
    try {
      const answer = await unwrap(
        api.POST('/api/assistant/ask', {
          body: {
            library_id: libraryId,
            messages: messages.value.slice(-KEPT).map((m) => ({
              role: m.role,
              text: m.text,
              games: m.games.map((g) => ({ id: g.id, title: g.title })),
            })),
          },
        }),
      )
      messages.value = [
        ...messages.value,
        { role: 'assistant', text: answer.text, games: answer.games },
      ]
      remaining.value = answer.remaining
    } catch (e) {
      failure.value = e instanceof ApiError ? e.message : ''
    } finally {
      pending.value = false
    }
  }

  /** Ask the unanswered question again. */
  function retry(libraryId: string) {
    const last = messages.value.at(-1)
    if (last?.role !== 'user') return
    messages.value = messages.value.slice(0, -1)
    return ask(libraryId, last.text)
  }

  return { messages, pending, failure, remaining, ask, retry, reset }
}
