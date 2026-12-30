<script setup lang="ts">
// "Delete this game or release?" (admins) – open while `entry` is set. Says what keeps it
// from being deleted instead, as long as somebody has something tied to it.
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import type { DoomedEntry } from '../composables/useCopyActions'

const props = defineProps<{
  /** Leads away from what is gone, before anything asks for it again. */
  leave: (entry: DoomedEntry) => unknown
}>()
const entry = defineModel<DoomedEntry | null>('entry', { required: true })
const { t } = useI18n()
const client = useQueryClient()

const uses = useQuery({
  queryKey: computed(() => ['uses', entry.value?.level, entry.value?.id]),
  queryFn: () => {
    const { level, id } = entry.value!
    return unwrap(
      level === 'work'
        ? api.GET('/api/catalog/works/{work_id}/uses', { params: { path: { work_id: id } } })
        : api.GET('/api/catalog/releases/{release_id}/uses', {
            params: { path: { release_id: id } },
          }),
    )
  },
  enabled: computed(() => !!entry.value),
  staleTime: 0,
  gcTime: 0,
})
const KINDS = ['copies', 'wishes', 'list_entries', 'plays', 'others'] as const
const reasons = computed(() => {
  const found = uses.data.value
  if (!found) return []
  if (found.last_release) return [t('works.deleteEntry.lastRelease')]
  return KINDS.filter((kind) => found[kind]).map((kind) =>
    t(`works.deleteEntry.uses.${kind}`, { n: found[kind] }, found[kind] ?? 0),
  )
})

const busy = ref(false)
const error = ref('')
const open = computed({
  get: () => !!entry.value,
  set: (value) => {
    if (value) return
    entry.value = null
    error.value = ''
  },
})
async function confirm() {
  const doomed = entry.value
  if (!doomed) return
  busy.value = true
  error.value = ''
  try {
    const { level, id } = doomed
    await unwrap(
      level === 'work'
        ? api.DELETE('/api/catalog/works/{work_id}', { params: { path: { work_id: id } } })
        : api.DELETE('/api/catalog/releases/{release_id}', {
            params: { path: { release_id: id } },
          }),
    )
    entry.value = null
    toast.success(t('works.deleteEntry.done', { title: doomed.title }))
    await props.leave(doomed)
    client.removeQueries({ queryKey: [level === 'work' ? 'works' : 'releases', id] })
    await client.invalidateQueries()
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.generic')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <ConfirmDialog
    v-model:open="open"
    :title="t(`works.deleteEntry.${entry?.level ?? 'release'}`)"
    :description="
      uses.data.value && !reasons.length
        ? t(`works.deleteEntry.hint.${entry?.level ?? 'release'}`, { title: entry?.title ?? '' })
        : (entry?.title ?? '')
    "
    :busy="busy"
    :disabled="!uses.data.value || !!reasons.length"
    :error="error || uses.error.value?.message"
    @confirm="confirm"
  >
    <div v-if="reasons.length" class="text-sm" data-testid="delete-blocked">
      <p v-if="!uses.data.value?.last_release" class="font-medium">
        {{ t('works.deleteEntry.blocked') }}
      </p>
      <ul v-if="!uses.data.value?.last_release" class="mt-1.5 list-disc space-y-0.5 pl-5">
        <li v-for="reason in reasons" :key="reason">{{ reason }}</li>
      </ul>
      <p v-else>{{ reasons[0] }}</p>
    </div>
  </ConfirmDialog>
</template>
