<script setup lang="ts">
// The assistant: a conversation about the library you are in, beside the page on a desktop
// and over it on a phone. An answer is a few sentences and the games it is about as cards
// (our own data – the model only names them); a card opens the game's page.
import { ArrowUp, RotateCcw, WandSparkles, X } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import CoverImage from '@/components/app/CoverImage.vue'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { keys } from '@/features/library/composables/queryKeys'
import { useProviders } from '@/features/library/composables/useReference'
import { hideKeyboard, touchOnly } from '@/lib/viewport'
import { useUiStore } from '@/stores/ui'
import AttachedCard from './AttachedCard.vue'
import ProposedChanges from './ProposedChanges.vue'
import { useAssistantChat } from '../composables/useAssistant'
import { useOpenGame, type Attachment } from '../composables/useOpenGame'

const { t, n } = useI18n()
const ui = useUiStore()
const route = useRoute()
const { id: libraryId, library } = useCurrentLibrary()
const client = useQueryClient()
// It may have changed the wishlist, also where the answer failed afterwards.
const { messages, pending, step, failure, remaining, attachedIn, ask, retry, reset } =
  useAssistantChat(() => void client.invalidateQueries({ queryKey: keys.trackings }))
const providers = useProviders()
const provider = computed(
  () =>
    (providers.data.value ?? []).find(
      (p) => p.kind === 'assistant' && p.name !== 'mcp' && p.enabled,
    )?.label ?? '',
)
const suggestions = computed(() =>
  (['next', 'short', 'paused', 'quests', 'change'] as const).map((key) =>
    t(`assistant.panel.suggestions.${key}`),
  ),
)

const draft = ref('')
const input = ref<HTMLTextAreaElement | null>(null)
const list = ref<HTMLElement | null>(null)

/** The open game goes along with the next question – once: after that the conversation has
 * it, until another one is opened. Taken off, it stays off until then, too. */
const openGame = useOpenGame()
const same = (a?: Attachment, b?: Attachment) => a?.kind === b?.kind && a?.id === b?.id
const detached = ref<Attachment>()
watch(openGame, (now) => {
  if (now && !same(now, detached.value)) detached.value = undefined
})
const attachment = computed(() =>
  same(openGame.value, attachedIn(libraryId.value)) || same(openGame.value, detached.value)
    ? undefined
    : openGame.value,
)

async function send() {
  const text = draft.value
  const game = attachment.value
  if (!text.trim() || pending.value) return
  draft.value = ''
  // On a phone the keyboard covers half the answer.
  hideKeyboard()
  await ask(libraryId.value, text, game)
}
function onEnter(event: KeyboardEvent) {
  if (event.shiftKey || event.isComposing) return
  event.preventDefault()
  void send()
}

// Keep the newest words in view, and the cursor in the field while the panel is open –
// not on a phone, where the keyboard would cover what the panel starts with.
watch([() => messages.value.length, pending, step, failure], async () => {
  await nextTick()
  if (list.value) list.value.scrollTop = list.value.scrollHeight
})
watch(
  () => ui.assistantOpen,
  async (open) => {
    if (!open) return
    await nextTick()
    // It is still sliding in: nothing may scroll to meet it.
    if (!touchOnly()) input.value?.focus({ preventScroll: true })
  },
  { immediate: true },
)
// On a phone the panel covers the page: a card that opens a game gives the page back.
watch(
  () => route.fullPath,
  () => {
    if (window.matchMedia('(max-width: 767px)').matches) ui.assistantOpen = false
  },
)
/** A page by its site, as people know it. */
const host = (url: string) => {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return url
  }
}
const hours = (value: number) =>
  t('assistant.panel.hours', { n: n(value, { maximumFractionDigits: value < 10 ? 1 : 0 }) })
const label = 'font-mono text-[11px] uppercase tracking-wider text-muted-foreground'
</script>

<template>
  <aside
    class="flex flex-col bg-background [--pane-width:24rem] max-md:fixed max-md:inset-x-0 max-md:top-(--vv-top) max-md:z-40 max-md:h-(--vv-height) max-md:after:absolute max-md:after:inset-x-0 max-md:after:top-full max-md:after:h-lvh max-md:after:bg-background md:w-(--pane-width) md:shrink-0 md:border-l"
    data-testid="assistant-panel"
    :aria-label="t('assistant.panel.title')"
  >
    <header class="flex h-12 shrink-0 items-center gap-2 border-b px-3">
      <WandSparkles class="size-4 text-primary" />
      <h2 class="min-w-0 flex-1 truncate text-sm font-semibold">
        {{ t('assistant.panel.title') }}
        <span v-if="library" class="font-normal text-muted-foreground">· {{ library.name }}</span>
      </h2>
      <Button
        v-if="messages.length"
        variant="ghost"
        size="icon-sm"
        :aria-label="t('assistant.panel.new')"
        :title="t('assistant.panel.new')"
        data-testid="assistant-new"
        @click="reset()"
      >
        <RotateCcw class="size-4" />
      </Button>
      <Button
        variant="ghost"
        size="icon-sm"
        :aria-label="t('assistant.panel.close')"
        data-testid="assistant-close"
        @click="ui.assistantOpen = false"
      >
        <X class="size-4" />
      </Button>
    </header>

    <div ref="list" class="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-3">
      <div v-if="!messages.length" class="my-auto grid gap-3" data-testid="assistant-empty">
        <p class="text-sm text-muted-foreground">
          {{ t('assistant.panel.about', { library: library?.name ?? '' }) }}
        </p>
        <div class="grid gap-1.5">
          <button
            v-for="suggestion in suggestions"
            :key="suggestion"
            type="button"
            class="rounded-md border bg-card px-3 py-2 text-left text-sm hover:bg-accent"
            data-testid="assistant-suggestion"
            @click="ask(libraryId, suggestion)"
          >
            {{ suggestion }}
          </button>
        </div>
        <p class="text-xs text-muted-foreground">
          {{ t('assistant.panel.privacy', { provider }) }}
        </p>
      </div>

      <template v-for="(message, index) in messages" :key="index">
        <div v-if="message.role === 'user'" class="ml-8 grid max-w-full gap-1 self-end">
          <AttachedCard
            v-if="message.attached"
            :game="message.attached"
            data-testid="assistant-sent-game"
          />
          <p
            class="justify-self-end rounded-lg bg-primary px-3 py-2 text-sm whitespace-pre-line text-primary-foreground"
            data-testid="assistant-question"
          >
            {{ message.text }}
          </p>
        </div>
        <div v-else class="grid gap-2" data-testid="assistant-answer">
          <p class="text-sm whitespace-pre-line">{{ message.text }}</p>
          <ProposedChanges v-for="id in message.changes" :id="id" :key="id" />
          <RouterLink
            v-for="game in message.games"
            :key="game.id"
            :to="{ name: 'work', params: { workId: game.id } }"
            class="flex gap-3 rounded-lg border bg-card p-2 hover:bg-accent"
            data-testid="assistant-game"
          >
            <CoverImage
              :src="game.cover_url"
              :title="game.title"
              :aspect="game.cover_aspect"
              class="w-12 shrink-0 self-start"
            />
            <div class="grid min-w-0 content-start gap-0.5">
              <p class="truncate text-sm font-medium">{{ game.title }}</p>
              <p :class="label" class="truncate">
                {{ game.platforms.join(' · ') }}
                <template v-if="game.hours !== null"> · {{ hours(game.hours) }}</template>
                <template v-if="game.play_status !== 'unplayed'">
                  · {{ t(`choices.play_status.${game.play_status}`) }}
                </template>
              </p>
              <p class="text-sm text-muted-foreground">{{ game.reason }}</p>
            </div>
          </RouterLink>
          <p v-if="message.sources?.length" :class="label" data-testid="assistant-sources">
            {{ t('assistant.panel.sources') }}
            <template v-for="(source, at) in message.sources" :key="source.url">
              <template v-if="at"> · </template>
              <a
                :href="source.url"
                :title="source.title"
                target="_blank"
                rel="noopener noreferrer"
                class="underline underline-offset-2 hover:text-foreground"
                >{{ host(source.url) }}</a
              >
            </template>
          </p>
        </div>
      </template>

      <p
        v-if="pending"
        class="flex items-center gap-2 text-sm text-muted-foreground"
        role="status"
        data-testid="assistant-pending"
      >
        <Spinner class="size-4 shrink-0" /> {{ step || t('assistant.panel.thinking') }}
      </p>
      <div
        v-if="failure !== null"
        class="grid gap-2 rounded-lg border border-destructive/40 p-3 text-sm"
        role="alert"
        data-testid="assistant-error"
      >
        <p class="text-destructive">{{ failure || t('assistant.panel.failed') }}</p>
        <Button variant="outline" size="sm" class="w-fit" @click="retry(libraryId)">
          <RotateCcw class="size-4" /> {{ t('assistant.panel.retry') }}
        </Button>
      </div>
    </div>

    <form
      class="shrink-0 border-t p-3 max-md:pb-[max(0.75rem,env(safe-area-inset-bottom))]"
      @submit.prevent="send()"
    >
      <AttachedCard
        v-if="attachment"
        :game="attachment"
        removable
        class="mb-2"
        data-testid="assistant-attached"
        @remove="detached = attachment"
      />
      <div
        class="flex items-end gap-2 rounded-lg border bg-muted/40 p-1.5 focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/30"
      >
        <textarea
          ref="input"
          v-model="draft"
          rows="2"
          maxlength="40000"
          enterkeyhint="send"
          class="max-h-40 min-h-10 min-w-0 flex-1 resize-none bg-transparent px-1.5 py-1 text-sm outline-none placeholder:text-muted-foreground"
          :placeholder="t('assistant.panel.placeholder')"
          :aria-label="t('assistant.panel.placeholder')"
          data-testid="assistant-input"
          @keydown.enter="onEnter"
          @keydown.esc="ui.assistantOpen = false"
        />
        <Button
          type="submit"
          size="icon-sm"
          :disabled="pending || !draft.trim()"
          :aria-label="t('assistant.panel.send')"
          data-testid="assistant-send"
        >
          <ArrowUp class="size-4" />
        </Button>
      </div>
      <p
        v-if="remaining !== null"
        class="mt-1.5 text-xs text-muted-foreground"
        data-testid="assistant-remaining"
      >
        {{ t('assistant.panel.remaining', { n: remaining }, remaining) }}
      </p>
    </form>
  </aside>
</template>
