<script setup lang="ts">
// Changes a model proposed. Nothing has happened yet: applying them is the person's click,
// and single entries can be left out of it. The same change to several entries is said once,
// with the entries and what they hold now below it.
import { Check, CircleSlash, UserRound, Users } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Spinner } from '@/components/ui/spinner'
import type { ChangeEntry } from '@/api/types'
import { errorMessage } from '@/features/manage/composables/format'
import { LEVELS } from '@/lib/itemFields'
import { useChangeSet } from '../composables/useChangeSet'
import { useChangeValues } from '../composables/useChangeValues'
import ChangeValue from './ChangeValue.vue'
import ProposedView from './ProposedView.vue'

const props = defineProps<{ id: string }>()
const { t } = useI18n()
const { label, joined } = useChangeValues()
const { changes, apply, discard } = useChangeSet(() => props.id)
const data = computed(() => changes.data.value)
const open = computed(() => data.value?.status === 'open')
const busy = computed(() => apply.isPending.value || discard.isPending.value)
const entries = computed(() => data.value?.entries ?? [])

const groups = computed(() => {
  const found = new Map<string, ChangeEntry[]>()
  for (const entry of entries.value) {
    const same = JSON.stringify([entry.level, entry.fields.map((f) => [f.name, f.new])])
    found.set(same, [...(found.get(same) ?? []), entry])
  }
  return [...found.values()].map((list) => ({ first: list[0]!, list }))
})

/** Long proposals start folded; what is hidden is counted and applied like the rest. */
const FIRST = 10
const unfolded = ref(false)
const visible = computed(() =>
  unfolded.value
    ? groups.value
    : groups.value.slice(0, FIRST).map((g) => ({ ...g, list: g.list.slice(0, FIRST) })),
)
const hidden = computed(
  () => entries.value.length - visible.value.reduce((sum, group) => sum + group.list.length, 0),
)

const skipped = ref(new Set<string>())
function pick(list: ChangeEntry[], on: unknown) {
  const next = new Set(skipped.value)
  for (const { id } of list) {
    if (on === true) next.delete(id)
    else next.add(id)
  }
  skipped.value = next
}
/** A group's checkbox covers all of it, also what is folded away. */
const whole = (first: ChangeEntry) => groups.value.find((g) => g.first.id === first.id)!.list
function picked(list: ChangeEntry[]): boolean | 'indeterminate' {
  const on = list.filter((entry) => !skipped.value.has(entry.id)).length
  return on === list.length ? true : on ? 'indeterminate' : false
}
/** A saved view it adds: one more thing to take or leave. */
const view = computed(() => data.value?.view ?? null)
const takesView = ref(true)
const parts = computed(() => entries.value.length + (view.value ? 1 : 0))
const count = computed(
  () =>
    entries.value.filter((e) => !skipped.value.has(e.id)).length +
    (view.value && takesView.value ? 1 : 0),
)
const pickable = computed(() => open.value && parts.value > 1)

const error = computed(() => {
  const failed = apply.error.value ?? discard.error.value
  return failed ? errorMessage(failed, t('errors.generic')) : ''
})
function confirm() {
  if (!data.value || busy.value) return
  apply.mutate({
    version: data.value.version,
    skip: [...skipped.value],
    skip_view: !takesView.value,
  })
}

/** The person's own play status and rating: no level of the catalog or the library. */
const own = (entry: ChangeEntry) => entry.level === 'play' || entry.level === 'rating'
const icon = (entry: ChangeEntry) =>
  LEVELS.find((level) => level.key === entry.level)?.icon ?? UserRound
const level = (entry: ChangeEntry) =>
  own(entry) ? t(`assistant.changes.levels.${entry.level}`) : t(`levels.${entry.level}`)
const where = (entry: ChangeEntry) =>
  [entry.region && t(`choices.region.${entry.region}`), entry.edition].filter(Boolean).join(' · ')
const game = (entry: ChangeEntry) => ({ name: 'work', params: { workId: entry.work_id } })
const page = (entry: ChangeEntry) =>
  ({
    work: game(entry),
    release: { name: 'release', params: { releaseId: entry.id } },
    item: { name: 'item', params: { itemId: entry.id } },
    play: game(entry),
    rating: game(entry),
  })[entry.level]
const before = (entry: ChangeEntry) =>
  entry.fields
    .map((field) => {
      const old = joined(field.name, field.old)
      return entry.fields.length > 1 ? `${label(field.name)}: ${old}` : old
    })
    .join(' · ')
/** Catalog entries are the same in every library: say so before they are changed. */
const shared = computed(() =>
  entries.value.some((entry) => entry.level === 'work' || entry.level === 'release'),
)
const LABEL = 'font-mono text-[11px] tracking-wider text-muted-foreground uppercase'
</script>

<template>
  <section
    class="@container grid min-w-0 gap-3"
    data-testid="proposed-changes"
    :data-status="data?.status"
  >
    <div v-if="changes.isPending.value" class="flex justify-center p-4">
      <Spinner class="size-5" />
    </div>
    <p
      v-else-if="!data"
      class="rounded-lg border bg-card p-4 text-sm text-muted-foreground"
      data-testid="changes-gone"
    >
      {{ errorMessage(changes.error.value, t('errors.generic')) }}
    </p>
    <p
      v-else-if="data.status === 'discarded'"
      class="flex items-center gap-2 rounded-lg border bg-card p-4 text-sm text-muted-foreground"
      data-testid="changes-discarded"
    >
      <CircleSlash class="size-4 shrink-0" /> {{ t('assistant.changes.discarded') }}
    </p>
    <template v-else>
      <header class="flex min-w-0 items-center gap-2 text-sm">
        <span
          v-if="!open"
          class="inline-flex shrink-0 items-center gap-1 rounded-full bg-success/15 px-2 py-0.5 text-xs font-medium"
        >
          <Check class="size-3.5 text-success" /> {{ t('assistant.changes.applied') }}
        </span>
        <span v-if="entries.length || !view" class="shrink-0 font-medium">
          {{ t('assistant.changes.count', { n: entries.length }, entries.length) }}
        </span>
        <span class="min-w-0 truncate text-muted-foreground">{{ data.library }}</span>
      </header>
      <p
        v-if="!entries.length && !view"
        class="rounded-lg border bg-card p-4 text-sm text-muted-foreground"
        data-testid="changes-none"
      >
        {{ t('assistant.changes.none') }}
      </p>
      <ProposedView
        v-if="view"
        v-model="takesView"
        :view="view"
        :library-id="data.library_id"
        :pickable="pickable"
      />

      <article
        v-for="{ first, list } in visible"
        :key="first.id"
        class="min-w-0 overflow-hidden rounded-lg border bg-card"
        data-testid="change-group"
      >
        <!-- One change to several entries: the change is the heading. -->
        <template v-if="whole(first).length > 1">
          <header class="flex gap-3 border-b bg-muted/40 p-3">
            <label v-if="pickable" class="mt-0.5">
              <span class="sr-only">{{ t('assistant.changes.pickAll') }}</span>
              <Checkbox
                :model-value="picked(whole(first))"
                data-testid="change-pick-group"
                @update:model-value="(on) => pick(whole(first), on)"
              />
            </label>
            <div class="grid min-w-0 flex-1 gap-2">
              <p class="flex items-center gap-1.5 text-xs text-muted-foreground">
                <component :is="icon(first)" class="size-3.5 shrink-0" />
                {{
                  t(
                    `assistant.changes.entries.${first.level}`,
                    { n: whole(first).length },
                    whole(first).length,
                  )
                }}
              </p>
              <div
                v-for="field in first.fields"
                :key="field.name"
                class="grid min-w-0 items-baseline gap-x-3 gap-y-0.5 @md:grid-cols-[8.5rem_1fr]"
              >
                <span :class="LABEL">{{ label(field.name) }}</span>
                <ChangeValue :field="field" only-new />
              </div>
            </div>
          </header>
          <ul class="divide-y">
            <li
              v-for="entry in list"
              :key="entry.id"
              class="flex items-center gap-3 px-3 py-2"
              :class="skipped.has(entry.id) && 'opacity-50'"
              data-testid="change-entry"
              :data-level="entry.level"
            >
              <label v-if="pickable">
                <span class="sr-only">{{ entry.title }}</span>
                <Checkbox
                  :model-value="!skipped.has(entry.id)"
                  data-testid="change-pick"
                  @update:model-value="(on) => pick([entry], on)"
                />
              </label>
              <CoverImage
                :src="entry.cover_url"
                :title="entry.title"
                :manufacturer="entry.badge?.manufacturer"
                fit="box"
                class="w-10 shrink-0"
              />
              <div class="grid min-w-0 flex-1 gap-1">
                <RouterLink
                  :to="page(entry)"
                  class="truncate text-sm font-medium hover:underline"
                  >{{ entry.title }}</RouterLink
                >
                <p class="flex min-w-0 items-center gap-2 text-xs text-muted-foreground">
                  <PlatformBadge v-if="entry.badge" :platform="entry.badge" class="shrink-0" />
                  <span class="truncate">{{ where(entry) }}</span>
                </p>
                <p
                  class="text-xs break-words text-muted-foreground @lg:hidden"
                  data-testid="change-before"
                >
                  {{ t('assistant.changes.before') }} {{ before(entry) }}
                </p>
              </div>
              <p class="hidden max-w-[45%] text-right text-xs text-muted-foreground @lg:block">
                <span class="block" :class="LABEL">{{ t('assistant.changes.before') }}</span>
                <span class="line-clamp-2 break-words">{{ before(entry) }}</span>
              </p>
            </li>
          </ul>
        </template>

        <!-- A change of its own: the entry is the heading. -->
        <div
          v-else
          class="flex gap-3 p-3"
          :class="skipped.has(first.id) && 'opacity-50'"
          data-testid="change-entry"
          :data-level="first.level"
        >
          <label v-if="pickable" class="mt-0.5">
            <span class="sr-only">{{ first.title }}</span>
            <Checkbox
              :model-value="!skipped.has(first.id)"
              data-testid="change-pick"
              @update:model-value="(on) => pick([first], on)"
            />
          </label>
          <CoverImage
            :src="first.cover_url"
            :title="first.title"
            :aspect="first.cover_aspect"
            :manufacturer="first.badge?.manufacturer"
            class="w-12 shrink-0 self-start @md:w-16"
          />
          <div class="grid min-w-0 flex-1 content-start gap-3">
            <div class="grid min-w-0 gap-1">
              <RouterLink :to="page(first)" class="text-sm font-medium break-words hover:underline">
                {{ first.title }}
              </RouterLink>
              <p class="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
                <span class="inline-flex items-center gap-1">
                  <component :is="icon(first)" class="size-3.5 shrink-0" />
                  {{ level(first) }}
                </span>
                <PlatformBadge v-if="first.badge" :platform="first.badge" />
                <span v-if="where(first)">{{ where(first) }}</span>
              </p>
            </div>
            <dl class="grid gap-2">
              <div
                v-for="field in first.fields"
                :key="field.name"
                class="grid min-w-0 items-baseline gap-x-3 gap-y-0.5 @md:grid-cols-[8.5rem_1fr]"
              >
                <dt :class="LABEL">{{ label(field.name) }}</dt>
                <dd class="min-w-0"><ChangeValue :field="field" /></dd>
              </div>
            </dl>
          </div>
        </div>
      </article>

      <Button
        v-if="hidden > 0"
        variant="outline"
        size="sm"
        class="justify-self-start"
        data-testid="changes-unfold"
        @click="unfolded = true"
      >
        {{ t('assistant.changes.more', { n: hidden }) }}
      </Button>

      <footer
        v-if="open"
        class="sticky bottom-0 z-10 grid gap-2 rounded-lg border bg-background/90 p-3 shadow-sm backdrop-blur"
      >
        <Alert v-if="error" variant="destructive" data-testid="changes-error">
          <AlertDescription>{{ error }}</AlertDescription>
        </Alert>
        <div class="flex flex-wrap items-center justify-end gap-2">
          <p
            v-if="shared"
            class="mr-auto flex items-center gap-1.5 text-xs text-muted-foreground"
            data-testid="changes-shared"
          >
            <Users class="size-3.5 shrink-0" /> {{ t('assistant.changes.shared') }}
          </p>
          <Button
            variant="ghost"
            size="sm"
            :disabled="busy"
            data-testid="changes-discard"
            @click="discard.mutate()"
          >
            {{ t('assistant.changes.discard') }}
          </Button>
          <Button
            size="sm"
            :disabled="busy || !count || changes.isFetching.value"
            data-testid="changes-apply"
            @click="confirm"
          >
            <Spinner v-if="apply.isPending.value" class="size-4" />
            <Check v-else class="size-4" />
            {{
              parts > 1
                ? t('assistant.changes.applyCount', { n: count })
                : t('assistant.changes.apply')
            }}
          </Button>
        </div>
      </footer>
    </template>
  </section>
</template>
