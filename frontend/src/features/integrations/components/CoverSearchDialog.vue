<script setup lang="ts">
// Covers from the covers sources for a game, one release or one copy, and a picture by its
// address. What is picked goes to `take`: it keeps it at once, or with the editor's changes.
import { CircleAlert, RotateCw, Search } from '@lucide/vue'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'
import { useRelease } from '@/features/items/composables/useItem'
import { useProviders } from '@/features/library/composables/useReference'
import { useWork } from '@/features/works/composables/useWork'
import { keyboard } from '@/lib/keyboard'
import { touchOnly } from '@/lib/viewport'
import {
  coverPreview,
  useCoverSearch,
  type CoverPick,
  type CoverTarget,
} from '../composables/useFacts'

const props = defineProps<{
  target: CoverTarget
  /** Only as this copy's own cover. */
  forCopy?: boolean
  take: (pick: CoverPick) => Promise<unknown>
}>()
const open = defineModel<boolean>('open', { required: true })
const { t } = useI18n()
const workId = computed(() => ('work' in props.target ? props.target.work : ''))
const releaseId = computed(() => ('release' in props.target ? props.target.release : ''))
const work = useWork(workId)
const release = useRelease(releaseId)
const providers = useProviders()
const sourceLabel = (name: string) =>
  providers.data.value?.find((p) => p.name === name)?.label ?? name
// IGDB's covers belong to the game: first for one, after the box art for a release.
const sources = computed(() => {
  const able = (providers.data.value ?? []).filter((p) => p.covers)
  const boxes = able.filter((p) => p.kind === 'covers')
  const games = able.filter((p) => p.kind !== 'covers')
  return (workId.value ? [...games, ...boxes] : [...boxes, ...games]).map((p) => p.name)
})
const hasSources = computed(() => sources.value.length > 0)
// The field starts with the game's title, so a search is changed rather than typed anew.
// Left as it is, the server also tries the title's shorter forms (without the edition).
const title = computed(() => work.data.value?.title ?? release.data.value?.title ?? '')
const about = computed(() =>
  [title.value, release.data.value?.platform.name].filter(Boolean).join(' · '),
)
const description = computed(() => {
  if (props.forCopy) return 'integrations.covers.descriptionCopy'
  return workId.value ? 'integrations.covers.descriptionGame' : 'integrations.covers.description'
})
const typed = ref('')
const query = ref('')
watch(
  title,
  (now, before) => {
    if (typed.value === (before ?? '')) typed.value = now
  },
  { immediate: true },
)

function search() {
  const wanted = typed.value.trim()
  query.value = wanted === title.value ? '' : wanted
}
// Every source answers on its own: what it found shows as soon as it is there, and each
// says whether it is still searching, found nothing or failed.
const answers = useCoverSearch(() => props.target, sources, query)
const states = computed(() =>
  sources.value.map((name, i) => {
    const answer = answers.value[i]
    // The source's own message (answered, but failed), else the request's.
    const failed = answer?.error
    const own = answer?.data?.error ?? ''
    const error = own === '' ? (failed?.message ?? '') : own
    return {
      name,
      searching: !answer || answer.isFetching,
      error,
      count: answer?.data?.candidates.length ?? 0,
      retry: () => void answer?.refetch(),
    }
  }),
)
const candidates = computed(() => answers.value.flatMap((a) => a.data?.candidates ?? []))
const searching = computed(() => states.value.some((s) => s.searching))

/** Pixel size per candidate: measured from the loaded preview (the original image), until
 * then what the source says (only some sources tell). */
const measured = reactive<Record<string, string>>({})
function measure(token: string, event: Event) {
  const img = event.target as HTMLImageElement
  if (img.naturalWidth) measured[token] = `${img.naturalWidth}×${img.naturalHeight}`
}
function sizeOf(c: { token: string; width: number | null; height: number | null }) {
  return measured[c.token] ?? (c.width && c.height ? `${c.width}×${c.height}` : '')
}

// A picture from anywhere (a shop's photo of the box), by its address; the server loads
// it and cuts the plain border away.
const address = ref('')
const trim = ref(true)
/** What is being taken: a token, or the address. */
const taking = ref('')
const error = ref('')
async function pick(what: CoverPick) {
  if (taking.value) return
  error.value = ''
  taking.value = 'token' in what ? what.token : what.url
  try {
    await props.take(what)
    open.value = false
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    taking.value = ''
  }
}
function takeAddress() {
  const url = address.value.trim()
  if (url) void pick({ url, trim: trim.value })
}
/** A field in it would bring the on-screen keyboard at once. */
const quiet = (event: Event) => touchOnly() && event.preventDefault()
</script>

<template>
  <Dialog v-model:open="open">
    <DialogContent
      class="flex h-dvh max-h-dvh w-full max-w-full flex-col gap-0 rounded-none p-0 sm:h-[min(85dvh,52rem)] sm:max-w-4xl sm:rounded-xl"
      data-testid="cover-dialog"
      @open-auto-focus="quiet"
    >
      <DialogHeader class="border-b p-4 pr-12">
        <DialogTitle>{{ t('integrations.covers.title') }}</DialogTitle>
        <DialogDescription>
          <span v-if="title" class="font-medium text-foreground">{{ about }}</span>
          – {{ t(description) }}
        </DialogDescription>
        <p v-if="error" class="text-sm text-destructive" role="alert" data-testid="cover-error">
          {{ error }}
        </p>
      </DialogHeader>
      <div class="grid min-h-0 flex-1 content-start gap-4 overflow-y-auto p-4">
        <form
          v-if="hasSources"
          class="flex gap-2"
          data-testid="cover-search"
          @submit.prevent="search"
        >
          <label class="relative flex flex-1 items-center">
            <Search class="pointer-events-none absolute left-2.5 size-4 text-muted-foreground" />
            <span class="sr-only">{{ t('integrations.facts.search') }}</span>
            <Input
              v-bind="keyboard.search"
              v-model="typed"
              class="pl-8"
              :placeholder="title"
              data-testid="cover-query"
            />
          </label>
          <Button type="submit" variant="outline">{{ t('integrations.facts.search') }}</Button>
        </form>

        <ul
          v-if="hasSources"
          class="flex flex-wrap gap-x-4 gap-y-1 text-xs"
          :aria-label="t('integrations.covers.sources')"
          data-testid="cover-sources"
        >
          <li
            v-for="state in states"
            :key="state.name"
            class="flex min-w-0 items-center gap-1.5"
            :data-testid="`cover-source-${state.name}`"
          >
            <span class="font-medium">{{ sourceLabel(state.name) }}</span>
            <template v-if="state.searching">
              <Spinner class="size-3" />
              <span class="text-muted-foreground">{{ t('integrations.covers.searching') }}</span>
            </template>
            <template v-else-if="state.error">
              <CircleAlert class="size-3.5 shrink-0 text-destructive" />
              <span class="text-destructive">{{ state.error }}</span>
              <button
                type="button"
                class="rounded-sm text-muted-foreground hover:text-foreground"
                :title="t('actions.retry')"
                :aria-label="t('actions.retry')"
                @click="state.retry"
              >
                <RotateCw class="size-3.5" />
              </button>
            </template>
            <span v-else class="tabular font-mono text-muted-foreground">
              {{
                state.count
                  ? t('integrations.covers.found', { n: state.count }, state.count)
                  : t('integrations.covers.nothing')
              }}
            </span>
          </li>
        </ul>

        <p
          v-if="providers.data.value && !hasSources"
          class="text-sm text-muted-foreground"
          data-testid="no-cover-sources"
        >
          {{ t('integrations.covers.noSources') }}
        </p>
        <div v-else-if="!candidates.length && searching" class="flex flex-wrap gap-3">
          <Skeleton v-for="i in 6" :key="i" class="h-52 w-36 rounded-md" />
        </div>
        <p v-else-if="!candidates.length" class="text-sm text-muted-foreground">
          {{ t('integrations.covers.none') }}
        </p>
        <ul v-else class="flex flex-wrap items-start gap-3" data-testid="cover-candidates">
          <li v-for="c in candidates" :key="c.token">
            <button
              type="button"
              class="group grid w-36 gap-1 rounded-md p-1 text-left hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none"
              :title="t('integrations.covers.take')"
              :disabled="!!taking"
              data-testid="cover-candidate"
              @click="pick({ token: c.token })"
            >
              <span class="relative block">
                <img
                  :src="coverPreview(c.token)"
                  :alt="c.title"
                  loading="lazy"
                  class="w-full rounded-sm border bg-muted object-contain"
                  :class="taking === c.token && 'opacity-50'"
                  @load="measure(c.token, $event)"
                />
                <Spinner v-if="taking === c.token" class="absolute inset-0 m-auto size-6" />
                <span
                  v-if="sizeOf(c)"
                  class="tabular absolute right-1 bottom-1 rounded-sm bg-background/85 px-1 py-0.5 font-mono text-[10px] text-foreground shadow-xs"
                  data-testid="cover-size"
                >
                  {{ sizeOf(c) }}
                </span>
              </span>
              <span class="truncate text-xs font-medium">{{ c.title }}</span>
              <span class="truncate font-mono text-[10px] text-muted-foreground uppercase">
                {{ [sourceLabel(c.source), c.platform, c.region].filter(Boolean).join(' · ') }}
              </span>
            </button>
          </li>
        </ul>

        <form
          class="grid gap-2 border-t pt-4"
          data-testid="cover-link"
          @submit.prevent="takeAddress"
        >
          <div>
            <h2 class="text-sm font-semibold">{{ t('integrations.covers.link.title') }}</h2>
            <p class="text-sm text-muted-foreground">{{ t('integrations.covers.link.hint') }}</p>
          </div>
          <div class="flex gap-2">
            <label class="flex-1">
              <span class="sr-only">{{ t('integrations.covers.link.label') }}</span>
              <Input
                v-bind="keyboard.exact"
                v-model="address"
                type="url"
                inputmode="url"
                autocomplete="off"
                :placeholder="t('integrations.covers.link.placeholder')"
                data-testid="cover-address"
              />
            </label>
            <Button type="submit" variant="outline" :disabled="!!taking || !address.trim()">
              <Spinner v-if="taking && taking === address.trim()" />
              {{ t('integrations.covers.link.take') }}
            </Button>
          </div>
          <label
            class="flex w-fit items-center gap-2 text-sm"
            :title="t('integrations.covers.link.trimHint')"
          >
            <Checkbox
              :model-value="trim"
              data-testid="cover-trim"
              @update:model-value="trim = $event === true"
            />
            {{ t('integrations.covers.link.trim') }}
          </label>
        </form>
      </div>
    </DialogContent>
  </Dialog>
</template>
