<script setup lang="ts">
// How far you are with the game, one line per platform: those you have a copy for, the
// one the page is about and every one you said something for; another of the game's
// platforms can be added. A status is saved as it is picked; a finished game can say
// "100 %" and when. It's yours alone – every member of a library has their own.
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import NativeSelect from '@/components/app/NativeSelect.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import type { Platform, PlayStateIn } from '@/api/types'
import { CHOICES } from '@/features/items/components/options'
import { usePlayStates } from '../composables/usePlayStates'

const props = defineProps<{
  workId: string
  /** Platforms that always have a line: your copies', the page's. */
  shown: Platform[]
  /** Every platform the game is on. */
  all: Platform[]
  /** In a narrow card: no box of its own, the platform by its badge alone, and only if
   * there are several. */
  compact?: boolean
}>()
const { t } = useI18n()
const { states, save } = usePlayStates(() => props.workId)

/** Platforms added by hand, until they have an entry of their own. */
const added = ref<string[]>([])
const rows = computed(() => {
  const entries = new Map((states.data.value ?? []).map((s) => [s.platform.id, s]))
  const platforms = new Map<string, Platform>()
  for (const platform of props.shown) platforms.set(platform.id, platform)
  for (const state of entries.values()) platforms.set(state.platform.id, state.platform)
  for (const platform of props.all)
    if (added.value.includes(platform.id)) platforms.set(platform.id, platform)
  return [...platforms.values()].map((platform) => ({
    platform,
    state: entries.get(platform.id),
  }))
})
const addable = computed(() =>
  props.all.filter((platform) => !rows.value.some((row) => row.platform.id === platform.id)),
)
const adding = ref('')
function add(id: string) {
  if (id) added.value = [...added.value, id]
  adding.value = ''
}

type Row = (typeof rows.value)[number]
function change(row: Row, patch: Partial<PlayStateIn>) {
  save.mutate({
    platformId: row.platform.id,
    body: {
      status: row.state?.status ?? 'unplayed',
      completed: row.state?.completed ?? false,
      finished_on: row.state?.finished_on ?? null,
      ...patch,
    },
  })
}
const dateOf = (event: Event) => (event.target as HTMLInputElement).value || null
</script>

<template>
  <div data-testid="play-states">
    <ul
      v-if="rows.length"
      :class="compact ? 'space-y-3' : 'divide-y overflow-hidden rounded-lg border bg-card'"
    >
      <li
        v-for="row in rows"
        :key="row.platform.id"
        class="flex flex-wrap items-center gap-x-3 gap-y-2"
        :class="!compact && 'px-4 py-2.5'"
        data-testid="play-state"
        :data-platform="row.platform.id"
      >
        <PlatformBadge v-if="!compact || rows.length > 1" :platform="row.platform" />
        <span v-if="!compact" class="min-w-0 flex-1 truncate text-sm">{{ row.platform.name }}</span>
        <span
          v-if="row.state && !row.state.manual"
          class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
          :title="t('game.play.autoHint')"
          data-testid="play-auto"
        >
          {{ t('game.play.auto') }}
        </span>
        <NativeSelect
          :class="compact ? 'min-w-32 flex-1' : 'w-full sm:w-44'"
          :model-value="row.state?.status ?? 'unplayed'"
          :aria-label="t('game.play.statusOn', { platform: row.platform.name })"
          :disabled="save.isPending.value"
          data-testid="play-status"
          @update:model-value="(status) => change(row, { status })"
        >
          <option v-for="status in CHOICES.play_status" :key="status" :value="status">
            {{ t(`choices.play_status.${status}`) }}
          </option>
        </NativeSelect>
        <div
          v-if="row.state?.status === 'finished'"
          class="flex w-full flex-wrap items-center justify-end gap-x-4 gap-y-2"
        >
          <label class="flex cursor-pointer items-center gap-2 text-sm">
            <Checkbox
              :model-value="row.state.completed"
              data-testid="play-completed"
              @update:model-value="(on) => change(row, { completed: on === true })"
            />
            {{ t('game.play.completed') }}
          </label>
          <label class="flex items-center gap-2 text-sm">
            <span class="text-muted-foreground">{{ t('game.play.finishedOn') }}</span>
            <Input
              type="date"
              class="w-40"
              :model-value="row.state.finished_on ?? ''"
              data-testid="play-finished-on"
              @change="(event: Event) => change(row, { finished_on: dateOf(event) })"
            />
          </label>
        </div>
      </li>
    </ul>
    <NativeSelect
      v-if="addable.length"
      v-model="adding"
      class="mt-3 w-56"
      :aria-label="t('game.play.add')"
      data-testid="play-add"
      @update:model-value="add"
    >
      <option value="">{{ t('game.play.add') }}</option>
      <option v-for="platform in addable" :key="platform.id" :value="platform.id">
        {{ platform.name }}
      </option>
    </NativeSelect>
  </div>
</template>
