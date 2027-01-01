<script setup lang="ts">
// The cover of one level: its own, or what is shown without one. A new one is kept with the
// other changes and saved with them.
import { Image as ImageIcon, ImageOff, ImageUp } from '@lucide/vue'
import { computed, defineAsyncComponent, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import { Button } from '@/components/ui/button'
import {
  loadCover,
  type CoverPick,
  type CoverTarget,
} from '@/features/integrations/composables/useFacts'
import type { FieldLevel } from '@/lib/itemFields'
import { useAuthStore } from '@/stores/auth'
import { NEW } from '../composables/blankRelease'
import { useEditor } from '../composables/useEditor'
import { useImageFacts } from '../composables/useImageFacts'
import EditorField from './EditorField.vue'
import ShownInstead from './ShownInstead.vue'

const CoverSearchDialog = defineAsyncComponent(
  () => import('@/features/integrations/components/CoverSearchDialog.vue'),
)

const props = defineProps<{ level: FieldLevel }>()
const { t } = useI18n()
const auth = useAuthStore()
const editor = useEditor()
const { covers } = editor

const id = computed(() => editor.ids.value[props.level])
const shown = computed(() => editor.coverOf(props.level))
const title = computed(() => editor.titleOf(props.level))
const { pixels, format, size } = useImageFacts(
  () => shown.value.src,
  () =>
    Object.values(editor.ids.value)
      .map((entry) => covers.of(entry))
      .find((draft) => draft?.url === shown.value.src)?.file,
)
const facts = computed(() => ({ pixels: pixels.value, format: format.value, size: size.value }))

/** Admins search for a game's or release's cover, a library's editors for a copy's. */
const target = computed<CoverTarget | null>(() => {
  const { level } = props
  if (level !== 'item' && !auth.isAdmin) return null
  const release = editor.ids.value.release
  // One that isn't saved yet has nothing to search by but its game.
  if (level === 'work' || release === NEW) return { work: editor.workId.value }
  return release ? { release } : null
})
const searching = ref(false)
async function take(pick: CoverPick) {
  const to = id.value
  if ('token' in pick) covers.putToken(to, pick.token)
  else covers.putFile(to, await loadCover(pick))
}

const input = ref<HTMLInputElement | null>(null)
function choose(event: Event) {
  const field = event.target as HTMLInputElement
  const file = field.files?.[0]
  if (file) covers.putFile(id.value, file)
  field.value = '' // the same file can be chosen again after an undo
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
          :key="shown.src ?? ''"
          :src="shown.src"
          :aspect="shown.aspect"
          :frame="shown.frame"
          :title="title"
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
          @change="choose"
        />
        <Button type="button" variant="outline" class="justify-start" @click="input?.click()">
          <ImageUp class="size-4" /> {{ t('items.uploadCover') }}
        </Button>
        <Button
          v-if="target"
          type="button"
          variant="outline"
          class="justify-start"
          data-testid="find-cover"
          @click="searching = true"
        >
          <ImageIcon class="size-4" /> {{ t('integrations.covers.search') }}
        </Button>
        <Button
          v-if="shown.own"
          type="button"
          variant="outline"
          class="justify-start"
          :data-testid="`cover-remove-${level}`"
          @click="editor.removeCover(level)"
        >
          <ImageOff class="size-4" /> {{ t('works.removeCover') }}
        </Button>
        <p class="text-xs text-muted-foreground">{{ t('editor.coverOnSave') }}</p>
      </div>
    </div>
    <CoverSearchDialog
      v-if="searching && target"
      v-model:open="searching"
      :target="target"
      :for-copy="level === 'item'"
      :take="take"
    />
  </EditorField>
</template>
