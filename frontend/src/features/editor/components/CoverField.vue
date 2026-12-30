<script setup lang="ts">
// The cover of one level: its own, or what is shown without one. Stored at once, not with
// the other changes.
import { Image as ImageIcon, ImageOff, ImageUp, RotateCcw } from '@lucide/vue'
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
import { NEW_ITEM } from '../composables/blankItem'
import { NEW } from '../composables/blankRelease'
import { useEditor } from '../composables/useEditor'
import { useImageFacts } from '../composables/useImageFacts'
import EditorField from './EditorField.vue'
import ShownInstead from './ShownInstead.vue'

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
      own: editor.ownCover('release'),
      frame: coverFrame(release.value),
    }
  return {
    of: item.value!,
    own: item.value!.has_cover_override,
    frame: coverFrame(item.value!.release),
  }
})
const { pixels, format, size } = useImageFacts(() => shown.value.of.cover_url)
const facts = computed(() => ({ pixels: pixels.value, format: format.value, size: size.value }))
/** What is still to be saved has nowhere to put a cover. */
const unsaved = computed(() => [NEW, NEW_ITEM].includes(editor.ids.value[props.level]))
/** Admins search for a game's or release's cover, a library's editors for a copy's. */
const search = computed(() => {
  const { level } = props
  if (unsaved.value || (level !== 'item' && !auth.isAdmin)) return null
  const query = { back: route.fullPath }
  if (level === 'work')
    return { name: 'game-cover-search', params: { workId: editor.workId.value }, query }
  if (!editor.release.value) return null
  return {
    name: 'cover-search',
    params: { releaseId: editor.release.value.id },
    query: level === 'item' ? { ...query, item: editor.ids.value.item } : query,
  }
})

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
    <!-- Picture, what it is, what can be done with it. As high on every level, whatever the
         cover's shape and the buttons there are. -->
    <div
      class="grid grid-cols-[auto_minmax(0,1fr)] gap-4 @lg:grid-cols-[auto_minmax(0,1fr)_12rem] @lg:gap-6"
    >
      <div class="flex h-48 w-32 items-start @lg:h-52 @lg:w-36">
        <CoverImage
          :src="shown.of.cover_url"
          :aspect="shown.of.cover_aspect"
          :frame="shown.frame"
          :title="shown.of.title"
          :class="shown.own ? 'max-h-full w-full' : 'max-h-full w-full opacity-50'"
        />
      </div>
      <div class="min-w-0">
        <dl class="grid gap-2.5" data-testid="cover-facts">
          <div v-for="(value, name) in facts" :key="name">
            <dt class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
              {{ t(`editor.image.${name}`) }}
            </dt>
            <dd class="tabular text-sm">{{ value || '–' }}</dd>
          </div>
        </dl>
        <ShownInstead class="mt-3" :level="level" />
      </div>
      <div class="col-span-2 flex min-h-34 flex-col gap-2 pointer-coarse:min-h-40 @lg:col-span-1">
        <input
          ref="input"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          class="hidden"
          :aria-label="t('items.uploadCover')"
          :data-testid="`cover-input-${level}`"
          @change="upload"
        />
        <Button
          v-if="!unsaved"
          type="button"
          variant="outline"
          class="justify-start"
          @click="input?.click()"
        >
          <ImageUp class="size-4" /> {{ t('items.uploadCover') }}
        </Button>
        <Button
          v-if="search"
          as-child
          variant="outline"
          class="justify-start"
          data-testid="find-cover"
        >
          <RouterLink :to="search">
            <ImageIcon class="size-4" /> {{ t('integrations.covers.search') }}
          </RouterLink>
        </Button>
        <Button
          v-if="shown.own"
          type="button"
          variant="outline"
          class="justify-start"
          :data-testid="`cover-remove-${level}`"
          @click="remove"
        >
          <component :is="level === 'work' ? ImageOff : RotateCcw" class="size-4" />
          {{ level === 'work' ? t('works.removeCover') : t('editor.useOriginal') }}
        </Button>
        <p class="text-xs text-muted-foreground">
          {{ t(unsaved ? 'editor.coverLater' : 'editor.coverAtOnce') }}
        </p>
        <p v-if="error" class="text-sm text-destructive" role="alert">{{ error }}</p>
      </div>
    </div>
  </EditorField>
</template>
