<script setup lang="ts">
import { ArrowLeft, CircleAlert, RotateCw, Search } from '@lucide/vue'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'
import { useItemById, useItemMutations, useRelease } from '@/features/items/composables/useItem'
import { useProviders } from '@/features/library/composables/useReference'
import { backTarget } from '@/features/works/composables/form'
import { useWork } from '@/features/works/composables/useWork'
import { keyboard } from '@/lib/keyboard'
import {
  coverPreview,
  useApplyCover,
  useCoverFromUrl,
  useCoverSearch,
  type CoverTarget,
} from '../composables/useFacts'

/** Covers from the covers sources for a game or one release; clicking one stores it locally –
 * as the cover of that (catalog), or with `?item=…` only as that copy's own cover. */
const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const workId = computed(() => String(route.params.workId ?? ''))
const releaseId = computed(() => String(route.params.releaseId ?? ''))
const target = computed<CoverTarget>(() =>
  workId.value ? { work: workId.value } : { release: releaseId.value },
)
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
  if (itemId.value) return 'integrations.covers.descriptionCopy'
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
const answers = useCoverSearch(target, sources, query)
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

const apply = useApplyCover()
const back = computed(() => backTarget(route.query.back))
const itemId = computed(() => (typeof route.query.item === 'string' ? route.query.item : ''))
// For a copy: its library comes with it.
const { libraryId } = useItemById(itemId)
const { coverFrom, coverFromUrl } = useItemMutations(libraryId)
const applyUrl = useCoverFromUrl()
const pending = computed(
  () =>
    apply.isPending.value ||
    coverFrom.isPending.value ||
    applyUrl.isPending.value ||
    coverFromUrl.isPending.value,
)
// A picture from anywhere (a shop's photo of the box), by its address; the server loads
// it and cuts the plain border away.
const address = ref('')
const trim = ref(true)
const loading = computed(() => applyUrl.isPending.value || coverFromUrl.isPending.value)

async function takeAddress() {
  const url = address.value.trim()
  if (!url) return
  try {
    if (itemId.value) {
      await coverFromUrl.mutateAsync({ id: itemId.value, url, trim: trim.value })
    } else {
      await applyUrl.mutateAsync({ target: target.value, url, trim: trim.value })
    }
    toast.success(t('integrations.covers.taken'))
    leave()
  } catch (e) {
    toast.error((e as Error).message)
  }
}

/** Back to where the search was opened from – as a step back in the history, so that
 * page's own "back" doesn't lead here again. Opened directly: to `?back=`. */
function leave() {
  if (window.history.state?.back) router.back()
  else void router.replace(back.value)
}

async function take(token: string) {
  try {
    if (itemId.value) {
      await coverFrom.mutateAsync({ id: itemId.value, token })
    } else {
      await apply.mutateAsync({ target: target.value, token })
    }
    toast.success(t('integrations.covers.taken'))
    leave()
  } catch (e) {
    toast.error((e as Error).message)
  }
}
</script>

<template>
  <div class="grid gap-4 p-4 md:px-6">
    <button
      type="button"
      class="inline-flex w-fit items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
      data-testid="cover-back"
      @click="leave"
    >
      <ArrowLeft class="size-3.5" /> {{ t('actions.back') }}
    </button>
    <header>
      <h1 class="text-lg font-semibold tracking-tight">{{ t('integrations.covers.title') }}</h1>
      <p class="text-sm text-muted-foreground">
        <span v-if="title" class="font-medium text-foreground">{{ about }}</span>
        –
        {{ t(description) }}
      </p>
    </header>

    <form v-if="hasSources" class="flex gap-2" data-testid="cover-search" @submit.prevent="search">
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
          :disabled="pending"
          data-testid="cover-candidate"
          @click="take(c.token)"
        >
          <span class="relative block">
            <img
              :src="coverPreview(c.token)"
              :alt="c.title"
              loading="lazy"
              class="w-full rounded-sm border bg-muted object-contain"
              @load="measure(c.token, $event)"
            />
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

    <form class="grid gap-2 border-t pt-4" data-testid="cover-link" @submit.prevent="takeAddress">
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
        <Button type="submit" variant="outline" :disabled="pending || !address.trim()">
          <Spinner v-if="loading" />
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
</template>
