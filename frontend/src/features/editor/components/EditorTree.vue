<script setup lang="ts">
// The game, below it its releases, below each this library's copies of it: what is chosen
// here is edited beside it. Who only keeps copies sees the releases they have as headings.
import { Gamepad2, Package } from '@lucide/vue'
import { computed, reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Item, Release } from '@/api/types'
import { NEW_ITEM } from '../composables/blankItem'
import { NEW } from '../composables/blankRelease'
import { useEditor } from '../composables/useEditor'
import { useEditorLabels } from '../composables/useEditorLabels'
import EditorTreeNode from './EditorTreeNode.vue'
import ReleaseIcon from './ReleaseIcon.vue'

const emit = defineEmits<{ pick: [] }>()
const { t } = useI18n()
const editor = useEditor()
const { copy: copyHint } = useEditorLabels()

const branches = computed(() =>
  editor.releases.value
    .map((release) => ({
      release,
      // Only copies one may edit.
      copies: editor.branchFor('item')
        ? editor.items.value.filter((i) => i.release.id === release.id)
        : [],
    }))
    .filter(({ copies }) => !editor.simple.value || copies.length),
)
const hint = (release: Release) =>
  [
    t(release.id === NEW && release.platform.id ? 'items.release.new' : 'levels.release'),
    t(`choices.region.${release.region}`),
    release.edition,
  ]
    .filter(Boolean)
    .join(' · ')
const nameOf = (copy: Item, copies: Item[]) =>
  copy.id === NEW_ITEM
    ? t('editor.newItem')
    : copies.length > 1
      ? `${t('levels.item')} ${copies.indexOf(copy) + 1}`
      : t('levels.item')
/** The release above the chosen copy keeps the copy: saving still leads back to it. */
const toRelease = (id: string) =>
  editor.branch(id === editor.ids.value.release ? { level: 'release' } : { release: id })

const folded = reactive(new Set<string>())
function fold(id: string) {
  if (!folded.delete(id)) folded.add(id)
}
// What was chosen elsewhere (the search) is never hidden in a folded branch.
watch(
  () => editor.ids.value[editor.level.value],
  () => {
    if (editor.level.value !== 'work') folded.delete(editor.workId.value)
    if (editor.level.value === 'item') folded.delete(editor.ids.value.release)
  },
)
</script>

<template>
  <nav :aria-label="t('editor.tree')" data-testid="editor-tree">
    <ul>
      <EditorTreeNode
        :id="editor.workId.value"
        :label="editor.titleOf('work')"
        :hint="t('levels.work')"
        :to="editor.simple.value ? undefined : editor.branch({ level: 'work' })"
        :folded="folded.has(editor.workId.value)"
        @fold="fold(editor.workId.value)"
        @pick="emit('pick')"
      >
        <template #icon><Gamepad2 class="size-5 shrink-0 opacity-70" /></template>
        <EditorTreeNode
          v-for="{ release, copies } in branches"
          :id="release.id"
          :key="release.id"
          :label="release.platform.name"
          :hint="hint(release)"
          :to="editor.simple.value ? undefined : toRelease(release.id)"
          :folded="folded.has(release.id)"
          @fold="fold(release.id)"
          @pick="emit('pick')"
        >
          <template #icon><ReleaseIcon :platform="release.platform" /></template>
          <template v-if="copies.length" #default>
            <EditorTreeNode
              v-for="copy in copies"
              :id="copy.id"
              :key="copy.id"
              :label="nameOf(copy, copies)"
              :hint="copyHint(copy)"
              :to="
                editor.branch({
                  item: copy.id,
                  ...(copy.id === NEW_ITEM ? { release: release.id } : {}),
                })
              "
              @pick="emit('pick')"
            >
              <template #icon><Package class="size-5 shrink-0 opacity-70" /></template>
            </EditorTreeNode>
          </template>
        </EditorTreeNode>
      </EditorTreeNode>
    </ul>
  </nav>
</template>
