<script setup lang="ts">
import { nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import type { Overview } from '@/api/types'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { useSaveOverview } from '../composables/useOverviews'

/** Asks before deleting a saved view and does it; loaded only when needed. */
const props = defineProps<{ view: Overview; libraryId: string }>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const { remove } = useSaveOverview(() => props.libraryId)

async function confirm() {
  const { view, libraryId } = props
  await remove.mutateAsync(view.id)
  emit('close')
  await nextTick()
  // Nobody stays on a view that is gone.
  if (route.name === 'explorer' && [undefined, view.id].includes(route.query.v as string))
    void router.push({ name: 'explorer', params: { libraryId } })
}
</script>

<template>
  <Dialog :open="true" @update:open="(v) => !v && emit('close')">
    <DialogContent class="sm:max-w-sm">
      <DialogHeader>
        <DialogTitle>{{ t('explorer.deleteView') }}</DialogTitle>
        <DialogDescription>{{
          t('explorer.deleteViewHint', { name: view.name })
        }}</DialogDescription>
      </DialogHeader>
      <DialogFooter>
        <Button variant="ghost" @click="emit('close')">{{ t('actions.cancel') }}</Button>
        <Button variant="destructive" data-testid="confirm-delete-view" @click="confirm">
          {{ t('actions.delete') }}
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
