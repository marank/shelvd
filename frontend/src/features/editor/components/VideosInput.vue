<script setup lang="ts">
// The game's trailers: those a source knows can be hidden, one's own – added by their
// address on YouTube – named and removed.
import { Eye, EyeOff, Plus, X } from '@lucide/vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { keyboard } from '@/lib/keyboard'
import { youtubeId } from '@/lib/youtube'
import type { VideoForm } from '../fields'

const model = defineModel<VideoForm[]>({ required: true })
const { t } = useI18n()
const address = ref('')
const problem = ref('')

const change = (id: string, values: Partial<VideoForm>) => {
  model.value = model.value.map((v) => (v.youtube_id === id ? { ...v, ...values } : v))
}
const remove = (id: string) => {
  model.value = model.value.filter((v) => v.youtube_id !== id)
}
function add() {
  if (!address.value.trim()) return
  const id = youtubeId(address.value)
  const known = model.value.some((v) => v.youtube_id === id)
  problem.value = !id ? t('editor.videos.invalid') : known ? t('editor.videos.known') : ''
  if (problem.value) return
  model.value = [...model.value, { youtube_id: id, name: '', hidden: false, source: 'manual' }]
  address.value = ''
}
</script>

<template>
  <div class="space-y-2">
    <ul v-if="model.length" class="divide-y rounded-md border">
      <li
        v-for="video in model"
        :key="video.youtube_id"
        class="flex items-center gap-2 px-2 py-1.5 text-sm"
        :data-testid="`edit-video-${video.youtube_id}`"
      >
        <Input
          v-if="video.source === 'manual'"
          :model-value="video.name"
          class="h-8 min-w-0 flex-1"
          maxlength="200"
          :placeholder="t('editor.videos.name')"
          :aria-label="t('editor.videos.name')"
          @update:model-value="change(video.youtube_id, { name: String($event) })"
        />
        <span
          v-else
          class="min-w-0 flex-1 truncate"
          :class="video.hidden && 'text-muted-foreground line-through'"
        >
          {{ video.name || video.youtube_id }}
        </span>
        <a
          :href="`https://www.youtube.com/watch?v=${video.youtube_id}`"
          target="_blank"
          rel="noopener noreferrer"
          class="shrink-0 text-xs text-primary hover:underline"
        >
          YouTube
        </a>
        <Button
          v-if="video.source === 'manual'"
          type="button"
          variant="ghost"
          size="icon-sm"
          :aria-label="t('editor.videos.remove')"
          data-testid="video-remove"
          @click="remove(video.youtube_id)"
        >
          <X class="size-4" />
        </Button>
        <Button
          v-else
          type="button"
          variant="ghost"
          size="icon-sm"
          :aria-label="video.hidden ? t('editor.videos.show') : t('editor.videos.hide')"
          :aria-pressed="video.hidden"
          data-testid="video-hide"
          @click="change(video.youtube_id, { hidden: !video.hidden })"
        >
          <EyeOff v-if="video.hidden" class="size-4" />
          <Eye v-else class="size-4" />
        </Button>
      </li>
    </ul>
    <div class="flex gap-2">
      <Input
        v-bind="keyboard.exact"
        id="work-videos"
        v-model="address"
        class="min-w-0 flex-1"
        placeholder="https://www.youtube.com/watch?v=…"
        :aria-label="t('editor.videos.address')"
        :aria-invalid="!!problem"
        @keydown.enter.prevent="add"
      />
      <Button
        type="button"
        variant="outline"
        class="h-9 pointer-coarse:h-10"
        data-testid="video-add"
        @click="add"
      >
        <Plus class="size-4" /> {{ t('editor.videos.add') }}
      </Button>
    </div>
    <p v-if="problem" class="text-xs text-destructive" role="alert">{{ problem }}</p>
  </div>
</template>
