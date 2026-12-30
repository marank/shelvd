<script setup lang="ts">
// How far the person is with the game on one platform; of a finished one also when, and
// whether completely.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import ChoiceSelect from '@/features/items/components/ChoiceSelect.vue'
import { useChoiceOptions } from '@/features/items/components/options'
import { useEditor } from '../composables/useEditor'
import type { PlayDraft } from '../composables/usePlayDraft'

const props = defineProps<{ id: string; platformId: string }>()
const { t } = useI18n()
const { play } = useEditor()
const options = useChoiceOptions()
const state = computed(() => play.stateOf(props.platformId))
const set = (patch: Partial<PlayDraft>) => play.setState(props.platformId, patch)
</script>

<template>
  <div class="min-w-0 space-y-2" :data-platform="platformId">
    <ChoiceSelect
      :id="id"
      :model-value="state.status"
      :options="options('play_status')"
      @update:model-value="(status) => set({ status: status as PlayDraft['status'] })"
    />
    <p v-if="play.automatic(platformId)" class="text-xs text-muted-foreground">
      {{ t('game.play.autoHint') }}
    </p>
    <div
      v-if="state.status === 'finished'"
      class="unfold flex flex-wrap items-center gap-x-4 gap-y-2 text-sm"
    >
      <label class="flex min-w-0 flex-1 items-center gap-2">
        <span class="text-muted-foreground">{{ t('game.play.finishedOn') }}</span>
        <Input
          type="date"
          class="min-w-36 flex-1"
          :model-value="state.finished_on ?? ''"
          :data-testid="`${id}-finished-on`"
          @update:model-value="(day) => set({ finished_on: String(day) || null })"
        />
      </label>
      <label class="flex cursor-pointer items-center gap-2 pointer-coarse:py-2">
        <Checkbox
          :model-value="state.completed"
          :data-testid="`${id}-completed`"
          @update:model-value="(on) => set({ completed: on === true })"
        />
        {{ t('game.play.completed') }}
      </label>
    </div>
  </div>
</template>
