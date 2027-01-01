<script setup lang="ts">
// The cover search outside the editor: what is picked becomes the cover at once – of the
// game or release (catalog), or with `itemId` only of that copy.
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { useItemMutations } from '@/features/items/composables/useItem'
import {
  useApplyCover,
  useCoverFromUrl,
  type CoverPick,
  type CoverTarget,
} from '../composables/useFacts'
import CoverSearchDialog from './CoverSearchDialog.vue'

const props = defineProps<{ target: CoverTarget; itemId?: string; libraryId: string }>()
const open = defineModel<boolean>('open', { required: true })
const { t } = useI18n()
const { coverFrom, coverFromUrl } = useItemMutations(() => props.libraryId)
const apply = useApplyCover()
const applyUrl = useCoverFromUrl()
async function take(pick: CoverPick) {
  const { target, itemId: id } = props
  if ('token' in pick)
    await (id ? coverFrom.mutateAsync({ id, ...pick }) : apply.mutateAsync({ target, ...pick }))
  else
    await (id
      ? coverFromUrl.mutateAsync({ id, ...pick })
      : applyUrl.mutateAsync({ target, ...pick }))
  toast.success(t('integrations.covers.taken'))
}
</script>

<template>
  <CoverSearchDialog v-model:open="open" :target="target" :for-copy="!!itemId" :take="take" />
</template>
