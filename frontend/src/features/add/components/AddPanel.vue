<script setup lang="ts">
// A step aside inside the dialog (where games go, one game's details): title, content and
// one button that leads back.
import { ArrowLeft } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'

defineProps<{ title: string; text: string; submitLabel: string; busy?: boolean }>()
defineEmits<{ back: []; submit: [] }>()
const { t } = useI18n()
</script>

<template>
  <form class="flex min-h-0 flex-1 flex-col" @submit.prevent="$emit('submit')">
    <header class="flex items-center gap-2 border-b px-2 py-2 sm:px-4">
      <Button
        type="button"
        variant="ghost"
        size="icon"
        :aria-label="t('actions.back')"
        data-testid="panel-back"
        @click="$emit('back')"
      >
        <ArrowLeft class="size-4" />
      </Button>
      <div class="min-w-0">
        <h3 class="truncate font-medium">{{ title }}</h3>
        <p class="text-xs text-muted-foreground">{{ text }}</p>
      </div>
    </header>
    <div
      class="grid min-h-0 flex-1 grid-cols-1 content-start gap-4 overflow-y-auto px-4 py-4 sm:px-6"
    >
      <slot />
    </div>
    <footer class="border-t px-4 py-3 sm:px-6">
      <Button type="submit" class="w-full pointer-coarse:h-11" :disabled="busy">
        <Spinner v-if="busy" />
        {{ submitLabel }}
      </Button>
    </footer>
  </form>
</template>
