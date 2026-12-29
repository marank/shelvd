<script setup lang="ts">
// The game, its releases and this library's copies: what is edited on the right. On phones
// one select.
import { Gamepad2, Package, Plus } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { coverFrame } from '@/lib/coverFrame'
import CoverImage from '@/components/app/CoverImage.vue'
import NativeSelect from '@/components/app/NativeSelect.vue'
import { Button } from '@/components/ui/button'
import { useAuthStore } from '@/stores/auth'
import { useEditor } from '../composables/useEditor'
import { useEditorLabels } from '../composables/useEditorLabels'
import EditorTreeRow from './EditorTreeRow.vue'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const editor = useEditor()
const { release: releaseLabel, copy: copyLabel } = useEditorLabels()

const tree = computed(() =>
  editor.releases.value.map((release) => ({
    release,
    copies: editor.items.value.filter((i) => i.release.id === release.id),
  })),
)
const newRelease = computed(() => ({
  name: 'release-new',
  query: { work: editor.workId.value, back: route.fullPath },
}))
const active = computed(() => editor.ids.value[editor.level.value])
const selected = computed({
  get: () => `${editor.level.value}:${active.value}`,
  set: (value: string) => {
    const [level, id] = value.split(':') as [string, string]
    void router.replace(editor.branch(level === 'work' ? {} : { [level]: id }))
  },
})
/** Who only keeps copies sees the releases they have some of. */
const shown = computed(() =>
  editor.simple.value ? tree.value.filter((r) => r.copies.length) : tree.value,
)
</script>

<template>
  <nav :aria-label="t('editor.tree')" data-testid="editor-tree">
    <div class="flex gap-2 lg:hidden">
      <NativeSelect v-model="selected" :aria-label="t('editor.tree')" data-testid="tree-select">
        <option v-if="!editor.simple.value" :value="`work:${editor.workId.value}`">
          {{ t('levels.work') }}
        </option>
        <template v-for="{ release, copies } in tree" :key="release.id">
          <option v-if="!editor.simple.value" :value="`release:${release.id}`">
            {{ t('levels.release') }}: {{ releaseLabel(release) }}
          </option>
          <option v-for="(copy, i) in copies" :key="copy.id" :value="`item:${copy.id}`">
            {{ t('levels.item') }}: {{ releaseLabel(release) }} –
            {{ copyLabel(copy, copies.length > 1 ? i + 1 : 0) }}
          </option>
        </template>
      </NativeSelect>
    </div>
    <div class="hidden lg:block">
      <template v-if="!editor.simple.value">
        <EditorTreeRow
          :id="editor.workId.value"
          :to="editor.branch({})"
          class="rounded-lg border bg-card"
          data-testid="tree-work"
        >
          <Gamepad2 class="size-4 shrink-0 opacity-70" />
          <span class="font-medium">{{ t('levels.work') }}</span>
        </EditorTreeRow>
        <h2
          class="mt-4 mb-1.5 px-1 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
        >
          {{ t('editor.releases') }} <span class="tabular">{{ tree.length }}</span>
        </h2>
      </template>
      <ul class="space-y-2">
        <li
          v-for="{ release, copies } in shown"
          :key="release.id"
          class="divide-y overflow-hidden rounded-lg border bg-card"
          :class="release.id === editor.ids.value.release && 'border-primary/40'"
        >
          <component
            :is="editor.simple.value ? 'div' : EditorTreeRow"
            v-bind="
              editor.simple.value
                ? { class: 'flex items-center gap-2.5 px-2.5 py-2 text-sm' }
                : { id: release.id, to: editor.branch({ release: release.id }) }
            "
            :data-testid="`tree-${release.id}`"
          >
            <span class="w-10 shrink-0">
              <CoverImage
                fit="box"
                :src="release.cover_url"
                :frame="coverFrame(release)"
                :aspect="release.cover_aspect"
                :title="release.title"
                :manufacturer="release.platform.manufacturer"
                class="w-full"
              />
            </span>
            <span class="min-w-0">
              <span class="block font-medium">{{ release.platform.name }}</span>
              <span class="block text-xs text-muted-foreground">
                {{
                  [t(`choices.region.${release.region}`), release.edition]
                    .filter(Boolean)
                    .join(' · ')
                }}
              </span>
            </span>
          </component>
          <EditorTreeRow
            v-for="(copy, i) in copies"
            :id="copy.id"
            :key="copy.id"
            :to="editor.branch({ item: copy.id })"
            class="pl-5"
            :data-testid="`tree-${copy.id}`"
          >
            <Package class="size-4 shrink-0 opacity-70" />
            <span class="min-w-0 truncate">{{
              copyLabel(copy, copies.length > 1 ? i + 1 : 0)
            }}</span>
          </EditorTreeRow>
        </li>
      </ul>
    </div>
    <Button
      v-if="auth.isAdmin"
      as-child
      size="sm"
      variant="ghost"
      class="mt-2 text-muted-foreground"
    >
      <RouterLink :to="newRelease" data-testid="new-release">
        <Plus class="size-4" /> {{ t('items.release.new') }}
      </RouterLink>
    </Button>
  </nav>
</template>
