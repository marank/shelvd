import { computed, ref } from 'vue'
import { api } from '@/api/client'
import { ApiError, unwrap } from '@/api/errors'
import type { AssistantEvent, AssistantGame } from '@/api/types'
import { useProviders } from '@/features/library/composables/useReference'
import type { Attachment } from './useOpenGame'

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
  /** The game that was open beside a question. */
  attached?: Attachment
  /** Changes proposed with an answer, by id. */
  changes?: string[]
  /** Pages of the web an answer rests on. */
  sources?: AssistantEvent['sources']
}

// One conversation for the whole app, in memory only: it survives closing the panel and
// moving between pages, not a reload. Nothing of it is stored on the server.
const messages = ref<ChatMessage[]>([])
const pending = ref(false)
/** What the assistant is looking up right now, in the server's words ('' before the first). */
const step = ref('')
/** Why the last question got no answer: the server's words, '' if it gave none. */
const failure = ref<string | null>(null)
const remaining = ref<number | null>(null)
const libraryOf = ref('')
/** Sent along with each question; older turns fall away. */
const KEPT = 12

const answered = (event: AssistantEvent): ChatMessage => ({
  role: 'assistant',
  text: event.text,
  games: event.games ?? [],
  changes: event.changes ?? [],
  sources: event.sources ?? [],
})

/** A message as it goes to the server: what was shown with it only by reference. */
const sent = ({ role, text, games, changes, attached }: ChatMessage) => ({
  role,
  text,
  games: games.map(({ id, title }) => ({ id, title })),
  ...(changes?.length ? { changes } : {}),
  ...(attached ? { attached: { kind: attached.kind, id: attached.id } } : {}),
})

/** The answer as it comes: a JSON object per line. */
async function* events(stream: ReadableStream<Uint8Array>): AsyncGenerator<AssistantEvent> {
  const reader = stream.getReader()
  const decoder = new TextDecoder()
  let rest = ''
  for (;;) {
    const { done, value } = await reader.read()
    rest += decoder.decode(value, { stream: !done })
    const lines = rest.split('\n')
    rest = done ? '' : (lines.pop() ?? '')
    for (const line of lines) if (line.trim()) yield JSON.parse(line) as AssistantEvent
    if (done) return
  }
}

/** `settled` is called once a question is through, answered or not. */
export function useAssistantChat(settled?: () => void) {
  function reset() {
    messages.value = []
    failure.value = null
  }

  async function ask(libraryId: string, question: string, attached?: Attachment) {
    const text = question.trim()
    if (!text || pending.value || !libraryId) return
    // Another library is another shelf: what was said about the last one doesn't apply.
    if (libraryOf.value !== libraryId) reset()
    libraryOf.value = libraryId
    failure.value = null
    messages.value = [...messages.value, { role: 'user', text, games: [], attached }]
    pending.value = true
    step.value = ''
    try {
      // What can't be asked at all is refused with a status; an answer that has begun
      // tells line by line what is looked up, and ends in the answer or in why there is none.
      const stream = (await unwrap(
        api.POST('/api/assistant/ask', {
          body: {
            library_id: libraryId,
            messages: messages.value.slice(-KEPT).map(sent),
          },
          parseAs: 'stream',
        }),
      )) as ReadableStream<Uint8Array> | null
      let complete = false
      for await (const event of stream ? events(stream) : []) {
        if (event.remaining != null) remaining.value = event.remaining
        if (event.type === 'step') step.value = event.text
        else if (event.type === 'error') failure.value = event.text
        else {
          messages.value = [...messages.value, answered(event)]
          complete = true
        }
      }
      // The connection ended before the last line.
      if (!complete) failure.value ??= ''
    } catch (e) {
      failure.value = e instanceof ApiError ? e.message : ''
    } finally {
      pending.value = false
      settled?.()
    }
  }

  /** Ask the unanswered question again. */
  function retry(libraryId: string) {
    const last = messages.value.at(-1)
    if (last?.role !== 'user') return
    messages.value = messages.value.slice(0, -1)
    return ask(libraryId, last.text, last.attached)
  }

  /** The game the conversation about this library already goes along with: the last one
   * attached to what is sent with the next question. */
  const attachedIn = (libraryId: string) =>
    libraryOf.value === libraryId
      ? messages.value
          .slice(1 - KEPT)
          .filter((message) => message.attached)
          .at(-1)?.attached
      : undefined

  return { messages, pending, step, failure, remaining, attachedIn, ask, retry, reset }
}
