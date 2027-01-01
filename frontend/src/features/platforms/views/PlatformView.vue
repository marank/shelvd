<script setup lang="ts">
import { ArrowLeft, ArrowRight, BookOpen, Building2, ImagePlus, Pencil } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { useLibrary } from '@/features/library/composables/useLibraries'
import { useOwned } from '@/features/library/composables/useOwned'
import TermGames from '@/features/terms/components/TermGames.vue'
import TermPage from '@/features/terms/components/TermPage.vue'
import TermSection from '@/features/terms/components/TermSection.vue'
import TermStage from '@/features/terms/components/TermStage.vue'
import TermText from '@/features/terms/components/TermText.vue'
import { useDescribers, type TermWork } from '@/features/terms/composables/useTermPages'
import { platformColor } from '@/lib/labels'
import { KIND_ICONS, describeRoute, imageRoute, platformPage, termPage } from '@/lib/terms'
import { useAuthStore } from '@/stores/auth'
import { usePlatform, usePlatformGames } from '../composables/usePlatforms'

/** A platform's page, like a company's: the stage with its logo and its device,
 * description, facts (generation, years,
 * manufacturer, predecessors and successors), what its games have in common and the
 * games themselves – from the whole catalog, the current library's marked. */
const { t } = useI18n()
const props = defineProps<{ platformId: string }>()
const auth = useAuthStore()
const platformId = computed(() => props.platformId)
const platform = usePlatform(platformId)
const games = usePlatformGames(platformId)
const { id: libraryId } = useCurrentLibrary()
const library = useLibrary(libraryId)
const owned = useOwned(libraryId)
const copies = (work: TermWork) => owned.data.value?.works.get(work.id) ?? 0

const allWorks = computed(() => games.data.value?.works ?? [])
const ownedCount = computed(() => allWorks.value.filter((w) => copies(w) > 0).length)
/** "2017", "2017–2025" or "–2025": when it was made. */
const lifetime = computed(() => {
  const p = platform.data.value
  if (!p?.release_year && !p?.discontinued) return ''
  return p.discontinued ? `${p.release_year ?? ''}–${p.discontinued}` : String(p.release_year)
})
const stats = computed(() => {
  const p = platform.data.value
  return [
    ...(p?.generation
      ? [{ key: 'generation', label: t('platforms.page.generation'), value: p.generation }]
      : []),
    ...(lifetime.value
      ? [
          {
            key: 'years',
            label: p?.discontinued ? t('platforms.page.built') : t('platforms.page.released'),
            value: lifetime.value,
          },
        ]
      : []),
    { key: 'games', label: t('terms.games'), value: allWorks.value.length },
    ...(libraryId.value && allWorks.value.length
      ? [
          {
            key: 'owned',
            label: t('terms.inLibrary', { library: library.data.value?.name ?? '' }),
            value: ownedCount.value,
            accent: true,
          },
        ]
      : []),
  ]
})

const describers = useDescribers('platforms')
const sources = computed(() =>
  describers.value.map((d) => ({ ...d, to: describeRoute('platforms', props.platformId, d.name) })),
)
const edit = computed(() => ({
  name: 'platform-edit',
  params: { platformId: platformId.value },
  query: { back: `/platforms/${platformId.value}` },
}))
</script>

<template>
  <TermPage
    :loaded="!!platform.data.value"
    :error="platform.isError.value"
    data-testid="PlatformView"
  >
    <template v-if="platform.data.value" #stage>
      <TermStage
        :title="platform.data.value.name"
        :logo="platform.data.value.image_url"
        :logo-tone="platform.data.value.image_tone"
        :photo="platform.data.value.photo_url"
        :photo-tone="platform.data.value.photo_tone"
        :color="platformColor(platform.data.value)"
        :works="allWorks"
        :stats="stats"
        :back="{ name: 'platforms' }"
        :menu-label="t('platforms.page.actions')"
        testid="platform"
      >
        <template #kicker>
          <RouterLink
            :to="{ name: 'platforms' }"
            class="inline-flex items-center gap-1.5 hover:text-foreground"
          >
            <component :is="KIND_ICONS.platforms" class="size-3.5" />
            {{ t('platforms.page.kicker') }}
          </RouterLink>
          <PlatformBadge :platform="platform.data.value" />
        </template>
        <template v-if="auth.isAdmin" #menu>
          <DropdownMenuItem as-child>
            <RouterLink :to="edit" data-testid="platform-edit">
              <Pencil class="size-4" /> {{ t('actions.edit') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem v-for="s in sources" :key="s.name" as-child>
            <RouterLink :to="s.to" :data-testid="`platform-describe-${s.name}`">
              <BookOpen class="size-4" />
              {{ t('terms.describe.menu', { source: s.label }) }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem v-if="describers.length" as-child>
            <RouterLink
              :to="imageRoute('platforms', platformId)"
              data-testid="platform-choose-image"
            >
              <ImagePlus class="size-4" /> {{ t('terms.images.menu') }}
            </RouterLink>
          </DropdownMenuItem>
        </template>

        <ul
          v-if="
            platform.data.value.manufacturer ||
            platform.data.value.predecessors.length ||
            platform.data.value.successors.length
          "
          class="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground"
          data-testid="platform-facts"
        >
          <li v-if="platform.data.value.manufacturer" class="inline-flex items-center gap-1.5">
            <Building2 class="size-3.5" />
            <RouterLink
              v-if="platform.data.value.manufacturer_company"
              :to="termPage('companies', platform.data.value.manufacturer_company.id)"
              class="text-foreground hover:underline"
              data-testid="platform-manufacturer"
            >
              {{ platform.data.value.manufacturer }}
            </RouterLink>
            <span v-else>{{ platform.data.value.manufacturer }}</span>
          </li>
          <li
            v-if="platform.data.value.predecessors.length"
            class="inline-flex flex-wrap items-center gap-1.5"
            data-testid="platform-predecessors"
          >
            <ArrowLeft class="size-3.5" /> {{ t('platforms.page.predecessors') }}
            <RouterLink
              v-for="p in platform.data.value.predecessors"
              :key="p.id"
              :to="platformPage(p.id)"
            >
              <PlatformBadge :platform="p" />
            </RouterLink>
          </li>
          <li
            v-if="platform.data.value.successors.length"
            class="inline-flex flex-wrap items-center gap-1.5"
            data-testid="platform-successors"
          >
            <ArrowRight class="size-3.5" /> {{ t('platforms.page.successors') }}
            <RouterLink
              v-for="p in platform.data.value.successors"
              :key="p.id"
              :to="platformPage(p.id)"
            >
              <PlatformBadge :platform="p" />
            </RouterLink>
          </li>
        </ul>
      </TermStage>
    </template>
    <template v-if="platform.data.value">
      <TermText
        :text="platform.data.value.description"
        :language="platform.data.value.description_language"
        :edit="edit"
        :sources="sources"
        class="max-w-3xl"
        testid="platform"
      />
      <TermSection
        :title="t('terms.related')"
        :terms="games.data.value?.related ?? []"
        data-testid="platform-related"
      />
      <TermGames
        :key="platformId"
        :works="allWorks"
        :copies="copies"
        :library="library.data.value?.name"
        :any-owned="ownedCount > 0"
        :pending="games.isPending.value"
        :unused="t('platforms.page.unused')"
        testid="platform"
      />
    </template>
  </TermPage>
</template>
