<script setup lang="ts">
// What moving a copy, moving a release and merging a game look like: where to, and below it the way out
// for what isn't listed.
import { useI18n } from 'vue-i18n'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Spinner } from '@/components/ui/spinner'
import { touchOnly } from '@/lib/viewport'

defineOptions({ inheritAttrs: false })
defineProps<{
  title: string
  hint: string
  /** What the button says, unless it moves something. */
  action?: string
  busy?: boolean
  disabled?: boolean
  error?: string
}>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [] }>()
const { t } = useI18n()
/** A field in it would bring the on-screen keyboard at once. */
const quiet = (event: Event) => touchOnly() && event.preventDefault()
</script>

<template>
  <Dialog v-model:open="open">
    <DialogContent
      v-bind="$attrs"
      class="max-h-[calc(100dvh-2rem)] gap-6 overflow-y-auto p-6 sm:max-w-xl"
      @open-auto-focus="quiet"
    >
      <DialogHeader class="pr-8">
        <DialogTitle class="text-lg">{{ title }}</DialogTitle>
        <DialogDescription class="leading-relaxed">{{ hint }}</DialogDescription>
      </DialogHeader>
      <div class="min-w-0 space-y-4"><slot /></div>
      <Alert v-if="error" variant="destructive">
        <AlertDescription>{{ error }}</AlertDescription>
      </Alert>
      <DialogFooter class="-mx-6 -mb-6 px-6">
        <Button type="button" variant="outline" @click="open = false">
          {{ t('actions.cancel') }}
        </Button>
        <Button
          type="button"
          data-testid="confirm-move"
          :disabled="busy || disabled"
          @click="emit('confirm')"
        >
          <Spinner v-if="busy" /> {{ action ?? t('works.move') }}
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
