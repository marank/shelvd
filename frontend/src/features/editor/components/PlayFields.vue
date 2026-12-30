<script setup lang="ts">
// What the person says of the game for themselves: how far they are – on the copy's
// platform, or on each of the game's – and how they liked it. Saved with the rest, though
// it belongs to neither the copy nor the catalog.
import { LockKeyhole } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Platform } from '@/api/types'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import RatingInput from '@/features/game/components/RatingInput.vue'
import { useEditor } from '../composables/useEditor'
import EditorField from './EditorField.vue'
import EditorGroup from './EditorGroup.vue'
import PlayStateInput from './PlayStateInput.vue'

const props = defineProps<{ level: 'work' | 'item' }>()
const { t } = useI18n()
const editor = useEditor()
const { play } = editor
const rating = play.rating

const unique = (platforms: Platform[]) => [...new Map(platforms.map((p) => [p.id, p])).values()]
/** All of the game's platforms, wherever a release or an entry says so. */
const all = computed(() =>
  unique([...(editor.work.value?.releases ?? []).map((r) => r.platform), ...play.platforms.value]),
)
const added = ref<string[]>([])
/** At the game: those with a copy here or an entry, the others can be added. */
const rows = computed(() => {
  const named = new Set([
    ...editor.items.value.map((item) => item.release.platform.id),
    ...play.platforms.value.map((p) => p.id),
    ...added.value,
  ])
  return all.value.filter((p) => all.value.length === 1 || named.has(p.id))
})
const others = computed(() => all.value.filter((p) => !rows.value.includes(p)))
const platformId = computed(() => editor.item.value?.release.platform.id ?? '')
</script>

<template>
  <EditorGroup :level="props.level" name="own">
    <p class="flex items-center gap-1.5 text-xs text-muted-foreground @lg:col-span-2">
      <LockKeyhole class="size-3.5 shrink-0" /> {{ t('editor.own.private') }}
    </p>
    <EditorField v-if="level === 'item'" level="item" name="play_status">
      <PlayStateInput id="item-play_status" :platform-id="platformId" />
    </EditorField>
    <EditorField v-else level="work" name="play_status" group wide>
      <div class="space-y-3">
        <div
          v-for="platform in rows"
          :key="platform.id"
          class="grid grid-cols-1 items-start gap-x-6 gap-y-1.5 @lg:grid-cols-2"
        >
          <label
            :for="`work-play-${platform.id}`"
            class="flex min-h-9 min-w-0 items-center gap-2 text-sm"
          >
            <PlatformBadge :platform="platform" />
            <span class="truncate">{{ platform.name }}</span>
          </label>
          <PlayStateInput :id="`work-play-${platform.id}`" :platform-id="platform.id" />
        </div>
        <!-- Holds no value: what is picked becomes a row above. -->
        <!-- eslint-disable-next-line vuejs-accessibility/form-control-has-label -- the trigger carries the label -->
        <Select
          v-if="others.length"
          model-value=""
          @update:model-value="(id) => added.push(String(id))"
        >
          <SelectTrigger
            class="w-full sm:w-60"
            :aria-label="t('game.play.add')"
            data-testid="add-play-platform"
          >
            <SelectValue :placeholder="t('game.play.add')" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem v-for="platform in others" :key="platform.id" :value="platform.id">
              {{ platform.name }}
            </SelectItem>
          </SelectContent>
        </Select>
      </div>
    </EditorField>
    <EditorField :level="level" name="rating" group :wide="level === 'work'" explain>
      <RatingInput v-model="rating" field />
    </EditorField>
  </EditorGroup>
</template>
