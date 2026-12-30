<script setup lang="ts">
// Which of the game's releases a copy is – open while `item` is set. What is its own stays:
// place, condition, purchase, title and cover.
import { Plus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import ReleaseDate from '@/components/app/ReleaseDate.vue'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import type { Item } from '@/api/types'
import { useItemMutations } from '@/features/items/composables/useItem'
import { useWork } from '@/features/works/composables/useWork'
import { useAuthStore } from '@/stores/auth'
import MoveDialog from './MoveDialog.vue'

const props = defineProps<{ libraryId: string }>()
const item = defineModel<Item | null>('item', { required: true })
/** `missing`: none of them is it, so a new one is needed. */
const emit = defineEmits<{ missing: [item: Item]; moved: [item: Item] }>()
const { t } = useI18n()
const auth = useAuthStore()
const { update } = useItemMutations(() => props.libraryId)
const work = useWork(() => item.value?.release.work_id ?? '')
const releases = computed(() =>
  [...(work.data.value?.releases ?? [])].sort(
    (a, b) => a.sort_date.localeCompare(b.sort_date) || a.id.localeCompare(b.id),
  ),
)

const open = computed({
  get: () => !!item.value,
  set: (value) => {
    if (!value) item.value = null
  },
})
const choice = ref('')
const error = ref('')
watch(item, (value) => {
  choice.value = value?.release.id ?? ''
  error.value = ''
})

async function move() {
  const copy = item.value
  if (!copy) return
  error.value = ''
  try {
    await update.mutateAsync({ id: copy.id, body: { release_id: choice.value } })
    item.value = null
    toast.success(t('works.moveCopy.done'))
    emit('moved', copy)
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.generic')
  }
}
function missing() {
  const copy = item.value
  item.value = null
  if (copy) emit('missing', copy)
}
</script>

<template>
  <MoveDialog
    v-model:open="open"
    data-testid="move-copy-dialog"
    :title="t('works.moveCopy.title')"
    :hint="t('works.moveCopy.hint')"
    :busy="update.isPending.value"
    :disabled="!choice || choice === item?.release.id"
    :error="error"
    @confirm="move"
  >
    <Spinner v-if="work.isPending.value" class="mx-auto my-6" />
    <ul
      v-else
      class="max-h-[45dvh] divide-y overflow-y-auto rounded-lg border"
      data-testid="release-choices"
    >
      <li v-for="release in releases" :key="release.id">
        <label
          class="flex cursor-pointer items-center gap-4 px-4 py-3.5 transition-colors hover:bg-muted/50"
          :class="choice === release.id && 'bg-muted/60'"
        >
          <input
            v-model="choice"
            type="radio"
            name="release"
            class="size-4 shrink-0 accent-primary"
            :value="release.id"
            :data-testid="`choose-${release.id}`"
          />
          <span class="min-w-0 flex-1 space-y-1">
            <span class="flex flex-wrap items-center gap-2">
              <PlatformBadge :platform="release.platform" />
              <span>{{ t(`choices.region.${release.region}`) }}</span>
              <span
                v-if="release.review_status === 'pending'"
                class="rounded-sm border px-1 font-mono text-[10px] tracking-wider text-muted-foreground uppercase"
                >{{ t('items.release.pending') }}</span
              >
            </span>
            <span v-if="release.edition" class="block truncate text-muted-foreground">{{
              release.edition
            }}</span>
          </span>
          <span class="shrink-0 space-y-1 text-right text-xs text-muted-foreground">
            <span class="block font-mono tabular"><ReleaseDate :release="release" /></span>
            <span v-if="release.id === item?.release.id" class="block">
              {{ t('items.release.current') }}
            </span>
          </span>
        </label>
      </li>
    </ul>
    <Button
      v-if="auth.canContribute"
      type="button"
      variant="ghost"
      size="sm"
      class="-ml-2"
      data-testid="release-missing"
      @click="missing"
    >
      <Plus class="size-4" /> {{ t('works.moveCopy.missing') }}
    </Button>
  </MoveDialog>
</template>
