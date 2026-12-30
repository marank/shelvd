<script setup lang="ts">
// Which game this one goes into (admins) – open while `work` is set. Its releases move over,
// the entry itself disappears.
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import type { Work } from '@/api/types'
import { useMergeWork } from '../composables/useMerge'
import MoveDialog from './MoveDialog.vue'
import WorkPicker from './WorkPicker.vue'

const props = defineProps<{
  /** Leads to the game that stays, before anything asks for the one that's gone. */
  follow: (merged: Work) => unknown
}>()
const work = defineModel<Work | null>('work', { required: true })
const { t } = useI18n()
const { merge, refresh } = useMergeWork()

const target = ref('')
const error = ref('')
watch(work, (value) => {
  if (!value) return
  target.value = ''
  error.value = ''
})
const open = computed({
  get: () => !!work.value,
  set: (value) => {
    if (!value) work.value = null
  },
})
const platforms = computed(() => [
  ...new Map(work.value?.releases.map((r) => [r.platform.id, r.platform])).values(),
])
/** The title minus any edition finds the entry it belongs to. */
const initialQuery = computed(() => (work.value?.title ?? '').split(/[:\-–(]/)[0]!.trim())

async function confirm() {
  const source = work.value
  if (!source) return
  error.value = ''
  try {
    const merged = await merge.mutateAsync({ workId: source.id, targetId: target.value })
    work.value = null
    toast.success(t('works.merged', { title: merged.title }))
    await props.follow(merged)
    await refresh()
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.generic')
  }
}
</script>

<template>
  <MoveDialog
    v-model:open="open"
    data-testid="merge-work-dialog"
    :title="t('works.mergeGame')"
    :hint="t('works.mergeHint')"
    :action="t('works.merge')"
    :busy="merge.isPending.value"
    :disabled="!target"
    :error="error"
    @confirm="confirm"
  >
    <template v-if="work">
      <div
        class="flex flex-wrap items-center gap-x-2 gap-y-1 rounded-lg bg-muted/50 px-4 py-3"
        data-testid="merge-source"
      >
        <span class="font-medium">{{ work.title }}</span>
        <PlatformBadge v-for="platform in platforms" :key="platform.id" :platform="platform" />
      </div>
      <div class="space-y-2">
        <p class="font-medium">{{ t('works.mergeInto') }}</p>
        <!-- As high whatever is found, so the dialog doesn't jump while one types. -->
        <div class="h-72">
          <WorkPicker
            v-model="target"
            :exclude="work.id"
            :initial-query="initialQuery"
            class="max-h-full grid-rows-[auto_minmax(0,1fr)]"
          />
        </div>
      </div>
    </template>
  </MoveDialog>
</template>
