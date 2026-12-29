<script setup lang="ts">
// The cover of one level: its own, or what is shown without one. Stored at once, not with
// the other changes.
import { Image as ImageIcon, ImageOff, ImageUp } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'
import CoverImage from '@/components/app/CoverImage.vue'
import { Button } from '@/components/ui/button'
import { useItemMutations, useReleaseMutations } from '@/features/items/composables/useItem'
import { useWorkCover } from '@/features/works/composables/useWork'
import { coverFrame } from '@/lib/coverFrame'
import type { FieldLevel } from '@/lib/itemFields'
import { useAuthStore } from '@/stores/auth'
import { useEditor } from '../composables/useEditor'
import EditorField from './EditorField.vue'

const props = defineProps<{ level: FieldLevel }>()
const { t } = useI18n()
const route = useRoute()
const auth = useAuthStore()
const editor = useEditor()
const workCover = useWorkCover(editor.workId)
const releases = useReleaseMutations(editor.libraryId)
const items = useItemMutations(editor.libraryId)

const shown = computed(() => {
  const { work, release, item } = editor
  if (props.level === 'work') return { of: work.value!, own: work.value!.has_cover, frame: null }
  if (props.level === 'release')
    return {
      of: release.value!,
      own: !!release.value!.cover_url && !release.value!.cover_from_game,
      frame: coverFrame(release.value),
    }
  return {
    of: item.value!,
    own: item.value!.has_cover_override,
    frame: coverFrame(item.value!.release),
  }
})
/** Admins search for a release's cover, a library's editors for a copy's. */
const search = computed(() =>
  editor.release.value && (props.level === 'item' || (props.level === 'release' && auth.isAdmin))
    ? {
        name: 'cover-search',
        params: { releaseId: editor.release.value.id },
        query: {
          back: route.fullPath,
          ...(props.level === 'item' ? { item: editor.ids.value.item } : {}),
        },
      }
    : null,
)

const input = ref<HTMLInputElement | null>(null)
const error = ref('')
async function run(action: () => Promise<unknown>, done: string) {
  error.value = ''
  try {
    await action()
    toast.success(t(done))
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.generic')
  }
}
function upload(event: Event) {
  const field = event.target as HTMLInputElement
  const file = field.files?.[0]
  if (!file) return
  const id = editor.ids.value[props.level]
  const store = {
    work: () => workCover.upload.mutateAsync(file),
    release: () => releases.uploadCover.mutateAsync({ id, file }),
    item: () => items.uploadCover.mutateAsync({ id, file }),
  }
  void run(store[props.level], 'items.coverUploaded')
}
function remove() {
  const id = editor.ids.value[props.level]
  const drop = {
    work: () => workCover.remove.mutateAsync(),
    release: () => releases.removeCover.mutateAsync(id),
    item: () => items.removeCover.mutateAsync(id),
  }
  void run(drop[props.level], props.level === 'item' ? 'items.coverReset' : 'works.coverRemoved')
}
</script>

<template>
  <EditorField :level="level" name="cover" group wide>
    <div class="flex items-start gap-4">
      <CoverImage
        :src="shown.of.cover_url"
        :aspect="shown.of.cover_aspect"
        :frame="shown.frame"
        :title="shown.of.title"
        :class="shown.own ? 'w-24 shrink-0' : 'w-24 shrink-0 opacity-50'"
      />
      <div class="flex min-w-0 flex-col items-start gap-1.5">
        <p v-if="!shown.own" class="text-xs text-muted-foreground" data-testid="cover-inherited">
          {{ t(`editor.coverFrom.${level}`) }}
        </p>
        <input
          ref="input"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          class="hidden"
          :aria-label="t('items.uploadCover')"
          :data-testid="`cover-input-${level}`"
          @change="upload"
        />
        <Button type="button" size="sm" variant="outline" @click="input?.click()">
          <ImageUp class="size-4" /> {{ t('items.uploadCover') }}
        </Button>
        <Button v-if="search" as-child size="sm" variant="outline" data-testid="find-cover">
          <RouterLink :to="search">
            <ImageIcon class="size-4" /> {{ t('integrations.covers.search') }}
          </RouterLink>
        </Button>
        <Button
          v-if="shown.own"
          type="button"
          size="sm"
          variant="ghost"
          :data-testid="`cover-remove-${level}`"
          @click="remove"
        >
          <ImageOff class="size-4" />
          {{ level === 'item' ? t('editor.useOriginal') : t('works.removeCover') }}
        </Button>
        <p class="text-xs text-muted-foreground">{{ t('editor.coverAtOnce') }}</p>
        <p v-if="error" class="text-sm text-destructive" role="alert">{{ error }}</p>
      </div>
    </div>
  </EditorField>
</template>
