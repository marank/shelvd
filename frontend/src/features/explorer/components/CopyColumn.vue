<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import DetailFields from '@/components/app/DetailFields.vue'
import MoreText from '@/components/app/MoreText.vue'
import type { Item } from '@/api/types'
import { useFactsOnOpen } from '@/features/integrations/composables/useFacts'
import FactList from '@/features/game/components/FactList.vue'
import WorkRating from '@/features/game/components/WorkRating.vue'
import PlayStates from '@/features/game/components/PlayStates.vue'
import { useCopyFacts, type CopyFact } from '@/features/game/composables/useCopyFacts'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import DeleteCopyDialog from '@/features/works/components/DeleteCopyDialog.vue'
import { releaseLabel } from '@/features/works/composables/labels'
import { useWork, useWorkItems } from '@/features/works/composables/useWork'
import { termPage } from '@/lib/terms'
import { DEFAULT_FIELDS, fieldLinks, useFieldValue, type ItemFieldKey } from '@/lib/itemFields'
import { coverFrame } from '@/lib/coverFrame'
import ColumnHead from './ColumnHead.vue'

/** The explorer's column for the clicked copy, in one piece like the game's page: the cover
 * with the person's own rating and status, what the game is about, where the copy is and what
 * it's worth, then one list of details – without saying what is the game's, the release's or
 * the copy's. Nothing is boxed. */
const props = defineProps<{
  libraryId: string
  item: Item
  /** The view's detail-column fields (default: DEFAULT_FIELDS.detail). */
  fields?: ItemFieldKey[]
}>()
/** The copy was deleted: the column has nothing left to show. */
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const value = useFieldValue()
const library = useLibrary(() => props.libraryId)
const editable = computed(() => canEdit(library.data.value?.role))
const workId = computed(() => props.item.release.work_id)
const work = useWork(workId)
const items = useWorkItems(() => props.libraryId, workId)
const copies = computed(() => items.data.value?.items ?? [])

// Play times, scores …: shown from the cache; opening a copy refreshes its game's stale
// ones (like the game's page).
useFactsOnOpen(workId)

const own = computed(() => props.fields ?? DEFAULT_FIELDS.detail)
/** As icon and value: where it stands, how it is, what it cost – always the first ones, the
 * others if the view has them. */
const FACTS: CopyFact[] = [
  'location.path',
  'owner.name',
  'copy.completeness',
  'copy.condition',
  'copy.format',
  'copy.tags',
  'copy.acquired',
  'copy.price',
  'copy.value',
]
const FACTS_IF_PICKED: ItemFieldKey[] = ['owner.name', 'copy.condition', 'copy.format', 'copy.tags']
const factsOf = useCopyFacts()
const facts = computed(() =>
  factsOf(
    props.item,
    FACTS.filter((key) => !FACTS_IF_PICKED.includes(key) || own.value.includes(key)),
  ),
)
/** One list for everything else, whosever it is: what kind of game, who made it, when it
 * came out, what's on the box – then the view's own. */
const DETAILS: ItemFieldKey[] = [
  'game.genres',
  'game.developers',
  'release.developers',
  'publisher.name',
  'game.series',
  'release.date',
  'game.first_release',
  'release.age_rating',
  'release.barcodes',
]
/** Said above already. */
const ELSEWHERE = new Set<ItemFieldKey>([
  ...FACTS,
  'game.title',
  'game.time_main',
  'game.critic_score',
  'platform.name',
  'release.region',
  'release.edition',
  'release.number',
  'release.year',
  'copy.status',
  'copy.notes',
])
const details = computed(() => {
  const { release } = props.item
  const keys = [...new Set([...DETAILS, ...own.value])].filter(
    (key) => !ELSEWHERE.has(key) && !key.startsWith('play.'),
  )
  const entries = keys
    .map((key) => ({
      key,
      parts: value.parts(key, release, props.item),
      links: fieldLinks(key, release),
    }))
    .filter((entry) => entry.parts.length)
  // The same twice says nothing: who made the game and this release, first and here.
  const text = (key: ItemFieldKey) => entries.find((e) => e.key === key)?.parts.join()
  return entries.filter(
    ({ key }) =>
      !(key === 'release.developers' && text(key) === text('game.developers')) &&
      !(key === 'game.first_release' && text(key) === text('release.date')),
  )
})
const notes = computed(() => (own.value.includes('copy.notes') ? props.item.notes : ''))
const releaseCount = computed(() => work.data.value?.releases.length ?? 0)
const series = computed(() => work.data.value?.series[0])
const removing = ref<Item | null>(null)
</script>

<template>
  <div class="@container space-y-6" data-testid="copy-column">
    <ColumnHead :item="item" :library-id="libraryId" :editable="editable" @remove="removing = item">
      <div data-testid="play-quick">
        <WorkRating :work-id="workId" compact />
        <PlayStates :work-id="workId" :shown="[item.release.platform]" :all="[]" compact />
      </div>
    </ColumnHead>

    <MoreText
      v-if="work.data.value?.summary"
      :text="work.data.value.summary"
      data-testid="column-summary"
    />

    <section v-if="facts.length || notes || copies.length > 1" data-testid="column-own">
      <h2 class="mb-2.5 text-sm font-semibold">{{ t('game.inCollection') }}</h2>
      <FactList :facts="facts" class="grid @sm:grid-cols-2" />
      <p
        v-if="notes"
        class="mt-3 border-l-2 pl-3 text-sm whitespace-pre-line text-muted-foreground"
        data-testid="column-notes"
      >
        {{ notes }}
      </p>
      <!-- Every copy of the game here, the clicked one marked. -->
      <ul v-if="copies.length > 1" class="-mx-2 mt-3 text-sm" data-testid="column-copies">
        <li v-for="copy in copies" :key="copy.id">
          <RouterLink
            :to="{ query: { ...$route.query, item: copy.id } }"
            replace
            class="flex items-center gap-3 rounded-md px-2 py-1.5 hover:bg-accent/50"
            :class="copy.id === item.id && 'bg-accent/40 font-medium'"
            :aria-current="copy.id === item.id ? 'true' : undefined"
            data-testid="column-copy"
          >
            <CoverImage
              :src="copy.cover_url"
              :aspect="copy.cover_aspect"
              :frame="coverFrame(copy.release)"
              :title="copy.title"
              :manufacturer="copy.release.platform.manufacturer"
              fit="box"
              class="size-9 shrink-0"
            />
            <span class="min-w-0 flex-1 truncate">{{ releaseLabel(copy.release) }}</span>
            <span class="truncate text-xs font-normal text-muted-foreground">
              {{ [copy.location?.path, value('copy.value', copy)].filter(Boolean).join(' · ') }}
            </span>
          </RouterLink>
        </li>
      </ul>
    </section>

    <section v-if="details.length" data-testid="column-details">
      <h2 class="mb-1 text-sm font-semibold">{{ t('works.details') }}</h2>
      <DetailFields :entries="details" variant="rows" />
    </section>

    <nav class="flex flex-wrap justify-between gap-x-4 gap-y-2 text-sm" data-testid="column-links">
      <RouterLink
        v-if="releaseCount"
        :to="{ name: 'work', params: { workId } }"
        class="inline-flex items-center gap-1 text-primary hover:underline"
        data-testid="column-releases"
      >
        {{ t('explorer.column.releases', { n: releaseCount }, releaseCount) }}
        <ArrowRight class="size-3.5" />
      </RouterLink>
      <RouterLink
        v-if="series"
        :to="termPage('series', series.id)"
        class="inline-flex items-center gap-1 text-primary hover:underline"
        data-testid="column-series"
      >
        {{ t('works.moreFromSeries', { series: series.name }) }}
        <ArrowRight class="size-3.5" />
      </RouterLink>
    </nav>

    <DeleteCopyDialog v-model:item="removing" :library-id="libraryId" @deleted="emit('close')" />
  </div>
</template>
