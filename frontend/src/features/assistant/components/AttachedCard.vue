<script setup lang="ts">
// The game that goes along with a question: above the field, where it can be taken off, and
// then with the message it was sent with.
import { X } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { Button } from '@/components/ui/button'
import type { Attachment } from '../composables/useOpenGame'

defineProps<{ game: Attachment; removable?: boolean }>()
defineEmits<{ remove: [] }>()
const { t } = useI18n()
</script>

<template>
  <div class="flex items-center gap-2 rounded-lg border bg-card p-1.5 text-foreground">
    <CoverImage :src="game.cover_url" :title="game.title" fit="box" class="size-9 shrink-0" />
    <p class="min-w-0 flex-1 truncate text-sm">{{ game.title }}</p>
    <PlatformBadge v-if="game.platform" :platform="game.platform" class="shrink-0" />
    <Button
      v-if="removable"
      variant="ghost"
      size="icon-sm"
      :aria-label="t('assistant.panel.detach')"
      :title="t('assistant.panel.detach')"
      data-testid="assistant-detach"
      @click="$emit('remove')"
    >
      <X class="size-4" />
    </Button>
  </div>
</template>
