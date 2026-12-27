<script setup lang="ts">
import { onMounted, ref, useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Overview } from '@/api/types'
import { useSaveOverview } from '../composables/useOverviews'

/** A view's name, changed where it stands: Enter or leaving the field saves, Escape doesn't. */
const props = defineProps<{ view: Overview; libraryId: string }>()
const emit = defineEmits<{ done: [] }>()
const { t } = useI18n()
const { update } = useSaveOverview(() => props.libraryId)
const input = useTemplateRef<HTMLInputElement>('input')
const draft = ref(props.view.name)
let finished = false

// After the menu has closed and handed focus back, so the input keeps it.
onMounted(() => setTimeout(() => input.value?.select(), 0))

function finish(keep: boolean) {
  // Taking the field away blurs it once more.
  if (finished) return
  finished = true
  const { id, name: before } = props.view
  const name = draft.value.trim()
  if (keep && name && name !== before) update.mutate({ id, body: { name } })
  emit('done')
}
</script>

<template>
  <input
    ref="input"
    v-model="draft"
    class="min-w-0 flex-1 bg-transparent outline-none"
    :aria-label="t('explorer.renameView')"
    data-testid="rename-view-input"
    @keydown.enter.prevent="finish(true)"
    @keydown.esc.prevent="finish(false)"
    @blur="finish(true)"
  />
</template>
