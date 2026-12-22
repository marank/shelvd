<script setup lang="ts">
// Which release a copy is: a box of another region, edition or date than its release is
// a copy of another release – one of the game's that are there, or a new one.
import { useQueryClient } from '@tanstack/vue-query'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import DatePrecisionInput from '@/components/app/DatePrecisionInput.vue'
import EditPage from '@/components/app/EditPage.vue'
import EditSection from '@/components/app/EditSection.vue'
import NativeSelect from '@/components/app/NativeSelect.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import ReleaseDate from '@/components/app/ReleaseDate.vue'
import { Label } from '@/components/ui/label'
import type { Release } from '@/api/types'
import { REGIONS, useCreateRelease, type Region } from '@/features/add/composables/useAddApi'
import { editorPage } from '@/lib/editor'
import { keys } from '@/features/library/composables/queryKeys'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { usePlatforms } from '@/features/library/composables/useReference'
import ForbiddenView from '@/features/library/views/ForbiddenView.vue'
import EditionInput from '@/features/works/components/EditionInput.vue'
import { useWork } from '@/features/works/composables/useWork'
import { useAuthStore } from '@/stores/auth'
import { useItemById, useItemMutations } from '../composables/useItem'

const NEW = 'new'

const { t } = useI18n()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const client = useQueryClient()
const itemId = computed(() => String(route.params.itemId))
const { item, libraryId } = useItemById(itemId)
const library = useLibrary(libraryId)
const editable = computed(() => canEdit(library.data.value?.role))
const current = computed(() => item.data.value?.release)
const workId = computed(() => current.value?.work_id ?? '')
const work = useWork(workId)
const platforms = usePlatforms()
const { update } = useItemMutations(libraryId)
const create = useCreateRelease()
const reach = computed(() =>
  library.data.value ? t('editor.reach.item', { library: library.data.value.name }) : '',
)
const back = computed(() => (item.data.value ? editorPage({ item: item.data.value }) : '/'))

const releases = computed(() =>
  [...(work.data.value?.releases ?? [])].sort(
    (a, b) => a.sort_date.localeCompare(b.sort_date) || a.id.localeCompare(b.id),
  ),
)

/** A release's id, or NEW for one that isn't in the catalog yet. */
const choice = ref('')
interface ReleaseForm {
  platform_id: string
  region: Region
  edition: string
  date: Pick<Release, 'release_precision' | 'release_date' | 'release_date_end'>
}
const form = reactive<ReleaseForm>({
  platform_id: '',
  region: 'pal',
  edition: '',
  date: { release_precision: 'day', release_date: null, release_date_end: null },
})
const loaded = ref(false)
watch(
  current,
  (value) => {
    if (!value || loaded.value) return
    loaded.value = true
    choice.value = value.id
    // A new one starts as the box's present release: only what differs needs changing.
    Object.assign(form, {
      platform_id: value.platform.id,
      region: value.region,
      edition: value.edition,
      date: {
        release_precision: value.release_precision,
        release_date: value.release_date,
        release_date_end: value.release_date_end,
      },
    })
  },
  { immediate: true },
)

/** The game's release that already is what the form describes. */
const same = computed(() =>
  releases.value.find(
    (r) =>
      r.platform.id === form.platform_id &&
      r.region === form.region &&
      r.edition.trim().toLowerCase() === form.edition.trim().toLowerCase() &&
      r.release_precision === form.date.release_precision &&
      r.release_date === form.date.release_date &&
      r.release_date_end === form.date.release_date_end,
  ),
)

const error = ref('')
const busy = computed(() => update.isPending.value || create.isPending.value)

async function target(): Promise<string> {
  if (choice.value !== NEW) return choice.value
  if (same.value) return same.value.id
  const created = await create.mutateAsync({
    // The game's title: the release has none of its own.
    title: work.data.value?.title ?? current.value!.work_title,
    work_id: workId.value,
    platform_id: form.platform_id,
    region: form.region,
    edition: form.edition.trim(),
    ...form.date,
  })
  await client.invalidateQueries({ queryKey: keys.work(workId.value) })
  return created.id
}

async function save() {
  if (busy.value || !current.value) return
  error.value = ''
  try {
    const releaseId = await target()
    if (releaseId !== current.value.id) {
      await update.mutateAsync({ id: itemId.value, body: { release_id: releaseId } })
      toast.success(t('items.release.moved'))
    }
    void router.push({ name: 'item', params: { itemId: itemId.value } })
  } catch (e) {
    error.value = e instanceof Error ? e.message : t('errors.generic')
  }
}
</script>

<template>
  <ForbiddenView v-if="item.data.value && library.data.value && !editable" />
  <EditPage
    v-else-if="item.data.value && current"
    :title="t('items.release.title')"
    :description="item.data.value.title"
    level="item"
    :reach="reach"
    :back="back"
    :busy="busy"
    :error="error"
    @submit="save"
  >
    <EditSection :title="t('items.release.which')" :description="t('items.release.whichHint')">
      <ul class="divide-y rounded-lg border text-sm sm:col-span-2" data-testid="release-choices">
        <li v-for="release in releases" :key="release.id">
          <label
            class="flex cursor-pointer items-center gap-3 px-3 py-2 hover:bg-muted/50"
            :class="choice === release.id && 'bg-muted/60'"
          >
            <input
              v-model="choice"
              type="radio"
              name="release"
              class="size-4 shrink-0"
              :value="release.id"
              :data-testid="`choose-${release.id}`"
            />
            <span class="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
              <PlatformBadge :platform="release.platform" />
              <span>{{ t(`choices.region.${release.region}`) }}</span>
              <span v-if="release.edition" class="truncate">· {{ release.edition }}</span>
              <span
                v-if="release.review_status === 'pending'"
                class="rounded-sm border px-1 font-mono text-[10px] tracking-wider text-muted-foreground uppercase"
                >{{ t('items.release.pending') }}</span
              >
            </span>
            <span class="font-mono text-xs tabular text-muted-foreground">
              <ReleaseDate :release="release" />
            </span>
            <span v-if="release.id === current.id" class="text-xs text-muted-foreground">
              {{ t('items.release.current') }}
            </span>
          </label>
        </li>
        <li v-if="auth.canContribute">
          <label
            class="flex cursor-pointer items-center gap-3 px-3 py-2 hover:bg-muted/50"
            :class="choice === NEW && 'bg-muted/60'"
          >
            <input
              v-model="choice"
              type="radio"
              name="release"
              class="size-4 shrink-0"
              :value="NEW"
              data-testid="choose-new"
            />
            {{ t('items.release.other') }}
          </label>
        </li>
      </ul>
    </EditSection>

    <EditSection
      v-if="choice === NEW"
      :title="t('items.release.new')"
      :description="t(auth.isAdmin ? 'items.release.newHint' : 'items.release.newHintReview')"
    >
      <div class="grid gap-1.5">
        <Label for="nr-platform">{{ t('fields.platform') }}</Label>
        <NativeSelect id="nr-platform" v-model="form.platform_id" required>
          <option v-for="p in platforms.data.value ?? []" :key="p.id" :value="p.id">
            {{ p.name }}
          </option>
        </NativeSelect>
      </div>
      <div class="grid gap-1.5">
        <Label for="nr-region">{{ t('fields.region') }}</Label>
        <NativeSelect id="nr-region" v-model="form.region">
          <option v-for="r in REGIONS" :key="r" :value="r">{{ t(`choices.region.${r}`) }}</option>
        </NativeSelect>
      </div>
      <div class="grid gap-1.5 sm:col-span-2">
        <Label for="nr-edition">{{ t('fields.edition') }}</Label>
        <EditionInput id="nr-edition" v-model="form.edition" />
      </div>
      <div class="grid gap-1.5 sm:col-span-2">
        <span class="text-sm font-medium">{{ t('fields.release_date') }}</span>
        <DatePrecisionInput v-model="form.date" />
      </div>
      <p v-if="same" class="text-sm text-muted-foreground sm:col-span-2" data-testid="same-release">
        {{ t('items.release.same') }}
      </p>
    </EditSection>
  </EditPage>
</template>
