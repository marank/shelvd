<script setup lang="ts">
import {
  Copy,
  Eye,
  EyeOff,
  Pencil,
  TextCursorInput,
  Trash2,
  UserRoundX,
  UsersRound,
} from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import type { Overview } from '@/api/types'
import { DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import {
  useOverviews,
  useSaveOverview,
  useShareView,
  viewContent,
} from '../composables/useOverviews'

/** What can be done with a saved view, the same in the sidebar and above the games: everything
 * for one's own, for a shared one only what concerns oneself – and ending the sharing, for the
 * library's owner. Renaming and the question before deleting are up to the place around it. */
const props = defineProps<{ view: Overview; libraryId: string }>()
const emit = defineEmits<{ rename: []; delete: [] }>()
const { t } = useI18n()
const router = useRouter()
const library = useLibrary(() => props.libraryId)
const overviews = useOverviews(() => props.libraryId)
const save = useSaveOverview(() => props.libraryId)
const share = useShareView(() => props.libraryId)

const own = computed(() => (overviews.data.value ?? []).filter((o) => o.mine).length)
const canShare = computed(() => {
  const role = library.data.value?.role
  return props.view.mine ? canEdit(role) || props.view.shared : role === 'owner'
})

/** Another one like it: a copy beside one's own, or somebody else's as one's own. */
async function copy() {
  const { view, libraryId } = props
  const made = await save.create.mutateAsync({
    ...viewContent(view),
    name: view.mine ? `${view.name} ${t('explorer.copySuffix')}` : view.name,
    position: own.value + 1,
  })
  void router.push({ name: 'explorer', params: { libraryId }, query: { v: made.id } })
}
</script>

<template>
  <template v-if="view.mine">
    <DropdownMenuItem as-child>
      <RouterLink
        :to="{ name: 'overview-edit', params: { libraryId, overviewId: view.id } }"
        data-testid="edit-view"
      >
        <Pencil class="size-4" /> {{ t('actions.edit') }}
      </RouterLink>
    </DropdownMenuItem>
    <DropdownMenuItem data-testid="rename-view" @select="emit('rename')">
      <TextCursorInput class="size-4" /> {{ t('explorer.renameView') }}
    </DropdownMenuItem>
  </template>
  <DropdownMenuItem data-testid="duplicate-view" @select="copy">
    <Copy class="size-4" />
    {{ t(view.mine ? 'explorer.duplicateView' : 'explorer.keepAsOwn') }}
  </DropdownMenuItem>
  <DropdownMenuItem
    v-if="!view.mine"
    data-testid="hide-view"
    @select="save.hide.mutate({ id: view.id, hidden: !view.hidden })"
  >
    <component :is="view.hidden ? Eye : EyeOff" class="size-4" />
    {{ t(view.hidden ? 'explorer.unhideView' : 'explorer.hideView') }}
  </DropdownMenuItem>
  <DropdownMenuItem v-if="canShare" data-testid="share-view" @select="share(view)">
    <component :is="view.shared ? UserRoundX : UsersRound" class="size-4" />
    {{ t(view.shared ? 'explorer.unshareView' : 'explorer.shareView') }}
  </DropdownMenuItem>
  <template v-if="view.mine">
    <DropdownMenuSeparator />
    <DropdownMenuItem
      variant="destructive"
      :disabled="own < 2"
      data-testid="delete-view"
      @select="emit('delete')"
    >
      <Trash2 class="size-4" />
      <span class="flex flex-col">
        {{ t('actions.delete') }}
        <span v-if="own < 2" class="text-[11px] text-muted-foreground">
          {{ t('explorer.lastView') }}
        </span>
      </span>
    </DropdownMenuItem>
  </template>
</template>
