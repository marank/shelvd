<script setup lang="ts">
import {
  CalendarCheck,
  CalendarClock,
  ExternalLink,
  PackageCheck,
  Pencil,
  ShoppingBag,
  Trash2,
} from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'
import type { Tracking, TrackingPatch } from '@/api/types'
import EntryMenu from '@/components/browse/EntryMenu.vue'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { editorPage } from '@/lib/editor'
import {
  TRACKING_STATUSES,
  useUpdateTracking,
  type TrackingStatus,
} from '../composables/useWatchlist'
import { stageOf } from '../lib/groups'
import { versionName } from '../lib/platforms'

/** What can be done with a wish: a button takes the next step – ordered, bought, arrived –,
 * everything else is in one menu. A tile only has room for the menu. */
const props = defineProps<{
  entry: Tracking
  /** The library you're in: "View game" opens the game there (never switches library). */
  libraryId?: string
  tile?: boolean
}>()
const emit = defineEmits<{ delete: [entry: Tracking] }>()
const { t } = useI18n()
const route = useRoute()
const update = useUpdateTracking()

const release = computed(() => props.entry.release)
const several = computed(() => props.entry.releases.length > 1)
const versions = computed(() =>
  props.entry.releases.map((r) => ({
    id: r.id,
    name: versionName(r, props.entry.releases, t(`choices.region.${r.region}`)),
  })),
)
const open = computed(() => ({ name: 'tracking-edit', params: { trackingId: props.entry.id } }))
const takeOver = computed(() => ({
  name: 'take-over',
  params: { trackingId: props.entry.id },
}))
const workLink = computed(() =>
  props.libraryId ? { name: 'work', params: { workId: release.value.work_id } } : null,
)
const dateLink = computed(() => editorPage({ release: release.value }, route.fullPath))

/** Mine and not in a library yet – owned on one platform, others may still be wanted –:
 * then there is a next step. */
const pending = computed(
  () => props.entry.is_mine && (several.value || !props.entry.owned_in.length),
)
/** What comes after wishing; undefined = it is on its way. */
const nextStatus = computed<TrackingStatus | undefined>(() => {
  const stage = stageOf(props.entry)
  if (stage === 'onTheWay') return undefined
  return stage === 'wanted' ? 'bought' : 'preordered'
})
const icon = computed(() => (nextStatus.value === 'bought' ? ShoppingBag : CalendarCheck))
const steps = computed(() => pending.value && !props.tile)

/** Awaited, not by callbacks: the entry moves to another section, and those of a row that
 * is gone aren't called. */
async function send(id: string, body: TrackingPatch, undo?: TrackingStatus) {
  try {
    const { id: changed, status } = await update.mutateAsync({ id, body })
    const name = t(`choices.tracking.${status}`)
    // Taken back on what was changed: a platform of several is an entry of its own by then.
    const action = undo && {
      label: t('actions.undo'),
      onClick: () => void send(changed, { status: undo }),
    }
    toast.success(t('tracking.statusChanged', { status: name }), { action })
  } catch (error) {
    toast.error((error as Error).message)
  }
}

/** One tap is enough, so a wrong one can be taken back. Of several platforms, one is meant. */
function setStatus(status: TrackingStatus, releaseId?: string) {
  const before = props.entry.status
  if (status === before) return
  void send(props.entry.id, { status, ...(releaseId && { release_id: releaseId }) }, before)
}
</script>

<template>
  <div class="flex shrink-0 items-center justify-end gap-1">
    <!-- What is bought is one platform's: with several, the button asks which. -->
    <DropdownMenu v-if="steps && nextStatus && several">
      <DropdownMenuTrigger as-child>
        <Button
          size="sm"
          variant="outline"
          data-testid="next-step"
          :disabled="update.isPending.value"
        >
          <component :is="icon" />
          <span class="max-sm:sr-only">{{ t(`choices.tracking.${nextStatus}`) }}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" class="w-60">
        <DropdownMenuLabel class="text-xs text-muted-foreground">
          {{ t('tracking.whichPlatform') }}
        </DropdownMenuLabel>
        <DropdownMenuItem
          v-for="v in versions"
          :key="v.id"
          :data-testid="`next-${v.id}`"
          @select="setStatus(nextStatus, v.id)"
        >
          {{ v.name }}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
    <Button
      v-else-if="steps && nextStatus"
      size="sm"
      variant="outline"
      data-testid="next-step"
      :disabled="update.isPending.value"
      @click="setStatus(nextStatus)"
    >
      <component :is="icon" />
      <span class="max-sm:sr-only">{{ t(`choices.tracking.${nextStatus}`) }}</span>
    </Button>
    <Button v-else-if="steps" as-child size="sm" data-testid="take-over">
      <RouterLink :to="takeOver">
        <PackageCheck />
        <span class="max-sm:sr-only">{{ t('tracking.arrived') }}</span>
      </RouterLink>
    </Button>
    <EntryMenu :label="t('tracking.actions', { title: release.title })">
      <template v-if="entry.is_mine">
        <DropdownMenuLabel v-if="!several" class="text-xs text-muted-foreground">
          {{ t('fields.status') }}
        </DropdownMenuLabel>
        <DropdownMenuRadioGroup
          v-if="!several"
          :model-value="entry.status"
          @update:model-value="(s) => setStatus(s as TrackingStatus)"
        >
          <DropdownMenuRadioItem
            v-for="s in TRACKING_STATUSES"
            :key="s"
            :value="s"
            :data-testid="`set-${s}`"
          >
            {{ t(`choices.tracking.${s}`) }}
          </DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator v-if="!several" />
        <!-- On a tile there is no button to ask which one. -->
        <template v-if="tile && several && nextStatus && pending">
          <DropdownMenuLabel class="text-xs text-muted-foreground">
            {{ t(`choices.tracking.${nextStatus}`) }}
          </DropdownMenuLabel>
          <DropdownMenuItem
            v-for="v in versions"
            :key="v.id"
            :data-testid="`next-${v.id}`"
            @select="setStatus(nextStatus, v.id)"
          >
            {{ v.name }}
          </DropdownMenuItem>
          <DropdownMenuSeparator />
        </template>
        <DropdownMenuItem v-if="pending && (nextStatus || tile)" as-child>
          <RouterLink :to="takeOver" data-testid="take-over-menu">
            <PackageCheck class="size-4" /> {{ t('tracking.takeOver') }}
          </RouterLink>
        </DropdownMenuItem>
      </template>
      <DropdownMenuItem as-child>
        <RouterLink :to="open" data-testid="edit">
          <Pencil class="size-4" /> {{ t('tracking.open') }}
        </RouterLink>
      </DropdownMenuItem>
      <DropdownMenuItem v-if="entry.release.can_edit" as-child>
        <RouterLink :to="dateLink" data-testid="change-date">
          <CalendarClock class="size-4" /> {{ t('tracking.changeDate') }}
        </RouterLink>
      </DropdownMenuItem>
      <DropdownMenuItem v-if="workLink" as-child>
        <RouterLink :to="workLink" data-testid="work-link">
          <ExternalLink class="size-4" /> {{ t('tracking.viewGame') }}
        </RouterLink>
      </DropdownMenuItem>
      <template v-if="entry.is_mine">
        <DropdownMenuSeparator />
        <DropdownMenuItem
          variant="destructive"
          data-testid="delete"
          @select="emit('delete', entry)"
        >
          <Trash2 class="size-4" /> {{ t('tracking.button.stop') }}
        </DropdownMenuItem>
      </template>
    </EntryMenu>
  </div>
</template>
