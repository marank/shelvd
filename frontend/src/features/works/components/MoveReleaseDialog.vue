<script setup lang="ts">
// Which game a release belongs to (admins) – open while `release` is set: another one, or
// one of its own. Its copies come along.
import { ArrowLeft, Plus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import type { Release } from '@/api/types'
import { keyboard } from '@/lib/keyboard'
import { useMoveRelease } from '../composables/useMerge'
import MoveDialog from './MoveDialog.vue'
import WorkPicker from './WorkPicker.vue'

const props = defineProps<{
  /** Leads to where it is now, before anything asks for a game that may be gone. */
  follow: (moved: Release) => unknown
}>()
const release = defineModel<Release | null>('release', { required: true })
const { t } = useI18n()
const { move, refresh } = useMoveRelease()

const own = ref(false)
const target = ref('')
const title = ref('')
const error = ref('')
watch(release, (value) => {
  if (!value) return
  own.value = false
  target.value = ''
  error.value = ''
  title.value = `${value.title} ${value.edition}`.trim()
})
const open = computed({
  get: () => !!release.value,
  set: (value) => {
    if (!value) release.value = null
  },
})

async function confirm() {
  const moving = release.value
  if (!moving) return
  error.value = ''
  try {
    const moved = await move.mutateAsync({
      releaseId: moving.id,
      workId: own.value ? undefined : target.value,
      title: own.value ? title.value.trim() : '',
    })
    release.value = null
    toast.success(t('works.releaseMoved'))
    await props.follow(moved)
    await refresh()
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.generic')
  }
}
</script>

<template>
  <MoveDialog
    v-model:open="open"
    data-testid="move-release-dialog"
    :title="t('works.moveRelease')"
    :hint="t('works.moveReleaseHint')"
    :busy="move.isPending.value"
    :disabled="own ? !title.trim() : !target"
    :error="error"
    @confirm="confirm"
  >
    <div
      v-if="release"
      class="flex flex-wrap items-center gap-x-2 gap-y-1 rounded-lg bg-muted/50 px-4 py-3"
      data-testid="moving-release"
    >
      <PlatformBadge :platform="release.platform" />
      <span>{{ t(`choices.region.${release.region}`) }}</span>
      <span v-if="release.edition" class="text-muted-foreground">· {{ release.edition }}</span>
    </div>
    <!-- As high whatever is found, so the dialog doesn't jump while one types. -->
    <div class="h-72">
      <WorkPicker
        v-if="!own"
        v-model="target"
        :exclude="release?.work_id ?? ''"
        class="max-h-full grid-rows-[auto_minmax(0,1fr)]"
      />
      <div v-else class="grid gap-2">
        <Label for="m-title">{{ t('works.newGameTitle') }}</Label>
        <Input v-bind="keyboard.name" id="m-title" v-model="title" />
        <p class="text-xs text-muted-foreground">{{ t('works.ownGameHint') }}</p>
      </div>
    </div>
    <Button
      type="button"
      variant="ghost"
      size="sm"
      class="-ml-2"
      data-testid="own-game"
      @click="own = !own"
    >
      <component :is="own ? ArrowLeft : Plus" class="size-4" />
      {{ t(own ? 'works.toOtherGame' : 'works.asOwnGame') }}
    </Button>
  </MoveDialog>
</template>
