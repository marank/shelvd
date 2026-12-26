<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import { Heart, Plus } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import type { Tracking } from '@/api/types'
import { Button } from '@/components/ui/button'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Skeleton } from '@/components/ui/skeleton'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { canEdit } from '@/features/library/composables/useLibraries'
import { cn } from '@/lib/utils'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import WatchlistRow from '../components/WatchlistRow.vue'
import {
  TRACKING_STATUSES,
  useDeleteTracking,
  useTrackings,
  type TrackingStatus,
} from '../composables/useWatchlist'
import { wishSections, type WishSection } from '../lib/groups'

const auth = useAuthStore()
const ui = useUiStore()
const { t, locale } = useI18n()
const current = useCurrentLibrary()

const scope = ref<'mine' | 'all'>('mine')
const trackings = useTrackings(() => scope.value === 'mine')
const statuses = ref<TrackingStatus[]>([])
const remove = useDeleteTracking()
const deleting = ref<Tracking | null>(null)

const deleteText = computed(() => {
  const title = deleting.value?.release.title ?? ''
  const several = (deleting.value?.releases.length ?? 0) > 1
  return t(several ? 'tracking.delete.textAll' : 'tracking.delete.text', { title })
})

const all = computed(() => trackings.data.value ?? [])
const counts = computed(() =>
  Object.fromEntries(
    TRACKING_STATUSES.map((s) => [s, all.value.filter((e) => e.status === s).length]),
  ),
)
const visible = computed(() =>
  statuses.value.length ? all.value.filter((e) => statuses.value.includes(e.status)) : all.value,
)
const sections = computed(() => wishSections(visible.value, locale.value))

function onScope(value: unknown) {
  if (value === 'mine' || value === 'all') scope.value = value
}

function toggleStatus(status: TrackingStatus) {
  statuses.value = statuses.value.includes(status)
    ? statuses.value.filter((s) => s !== status)
    : [...statuses.value, status]
}

/** A section's lists: one, or one per period with its heading. */
function listsOf({ kind, entries, dates }: WishSection) {
  if (!dates.length) return [{ key: kind, title: '', entries }]
  return dates.map((g) => ({
    key: g.key,
    title: g.kind === 'tba' ? t('tracking.tba') : g.label,
    entries: g.entries,
  }))
}

/** With the library you're in, if you may add there: a wish can go to its members too. */
function addWish() {
  const editable = canEdit(current.library.value?.role)
  ui.openAdd(editable ? current.id.value : '', 'search', 'track')
}

async function confirmDelete() {
  const entry = deleting.value
  if (!entry) return
  try {
    await remove.mutateAsync(entry.id)
    deleting.value = null
    toast.success(t('tracking.delete.done'))
  } catch (error) {
    toast.error((error as Error).message)
  }
}
</script>

<template>
  <header class="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3 md:px-6">
    <div class="min-w-0 flex-1">
      <h1 class="text-lg font-semibold tracking-tight">{{ t('tracking.title') }}</h1>
      <p class="text-sm text-muted-foreground">{{ t('tracking.subtitle') }}</p>
    </div>
    <Button v-if="auth.canContribute" size="sm" data-testid="add-wish" @click="addWish">
      <Plus class="size-4" /> {{ t('actions.addGame') }}
    </Button>
  </header>

  <div class="grid gap-6 p-4 md:px-6">
    <!-- One filter row: whose entries, then which status. -->
    <div class="flex flex-wrap items-center gap-1.5" data-testid="filters">
      <ToggleGroup
        type="single"
        variant="outline"
        size="sm"
        class="mr-2"
        :model-value="scope"
        :aria-label="t('tracking.scope.label')"
        data-testid="scope"
        @update:model-value="onScope"
      >
        <ToggleGroupItem value="mine" data-testid="scope-mine">
          {{ t('tracking.scope.mine') }}
        </ToggleGroupItem>
        <ToggleGroupItem value="all" data-testid="scope-all">
          {{ t('tracking.scope.all') }}
        </ToggleGroupItem>
      </ToggleGroup>
      <div
        v-if="all.length"
        class="flex flex-wrap gap-1.5"
        role="group"
        :aria-label="t('tracking.filter')"
      >
        <button
          v-for="s in TRACKING_STATUSES"
          :key="s"
          type="button"
          :aria-pressed="statuses.includes(s)"
          :data-testid="`filter-${s}`"
          :class="
            cn(
              'inline-flex h-7 items-center gap-1.5 rounded-full border px-3 text-xs transition-colors',
              statuses.includes(s)
                ? 'border-foreground bg-foreground text-background'
                : 'bg-background text-muted-foreground hover:bg-muted hover:text-foreground',
            )
          "
          @click="toggleStatus(s)"
        >
          {{ t(`choices.tracking.${s}`) }}
          <span class="font-mono tabular opacity-70">{{ counts[s] }}</span>
        </button>
      </div>
    </div>

    <div v-if="trackings.isPending.value" class="grid gap-1">
      <Skeleton v-for="n in 4" :key="n" class="h-12 rounded-md" />
    </div>
    <p v-else-if="trackings.isError.value" class="text-sm text-destructive" role="alert">
      {{ trackings.error.value?.message }}
    </p>
    <Empty v-else-if="!all.length" class="mx-auto max-w-lg border" data-testid="empty">
      <EmptyHeader>
        <EmptyMedia variant="icon"><Heart /></EmptyMedia>
        <EmptyTitle>{{ t('tracking.emptyTitle') }}</EmptyTitle>
        <EmptyDescription>{{ t('tracking.emptyText') }}</EmptyDescription>
        <EmptyDescription class="flex items-start gap-1.5 text-xs">
          {{ auth.canContribute ? t('tracking.emptyHint') : t('tracking.emptyHintWatch') }}
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
    <p v-else-if="!sections.length" class="text-sm text-muted-foreground" data-testid="no-match">
      {{ t('tracking.noMatch') }}
    </p>

    <section
      v-for="section in sections"
      :key="section.kind"
      class="grid gap-2"
      :data-testid="`section-${section.kind}`"
    >
      <header class="flex flex-wrap items-baseline gap-x-2">
        <h2 class="font-medium">{{ t(`tracking.sections.${section.kind}.title`) }}</h2>
        <p class="text-xs text-muted-foreground">
          {{ t(`tracking.sections.${section.kind}.text`) }}
        </p>
        <span class="ml-auto font-mono text-xs text-muted-foreground tabular">
          {{ section.entries.length }}
        </span>
      </header>
      <template v-for="group in listsOf(section)" :key="group.key">
        <h3
          v-if="group.title"
          class="mt-1 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
          data-testid="period"
        >
          {{ group.title }}
        </h3>
        <ul class="divide-y rounded-lg border bg-card">
          <li v-for="entry in group.entries" :key="entry.id" class="min-w-0">
            <WatchlistRow
              :entry="entry"
              :library-id="current.id.value"
              @delete="deleting = $event"
            />
          </li>
        </ul>
      </template>
    </section>
  </div>

  <ConfirmDialog
    :open="!!deleting"
    :title="t('tracking.delete.title')"
    :description="deleteText"
    :busy="remove.isPending.value"
    @update:open="(open) => !open && (deleting = null)"
    @confirm="confirmDelete"
  />
</template>
