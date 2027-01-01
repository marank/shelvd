<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import {
  BookOpen,
  Building2,
  Crown,
  ExternalLink,
  ImagePlus,
  MapPin,
  Merge,
  Pencil,
} from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { useLibrary } from '@/features/library/composables/useLibraries'
import { TERM_ICONS, termList, termPage } from '@/lib/terms'
import { countryName } from '@/lib/displayNames'
import { cn } from '@/lib/utils'
import TermGames from '../components/TermGames.vue'
import TermPage from '../components/TermPage.vue'
import TermSection from '../components/TermSection.vue'
import TermStage from '../components/TermStage.vue'
import TermText from '../components/TermText.vue'
import { useOwned } from '@/features/library/composables/useOwned'
import { termGames, useDescribers, useTerm, type TermWork } from '../composables/useTermPages'
import { useTermRoute } from '../composables/useTermRoute'

/** A company's, genre's or series' page: the stage with its logo and figures, description,
 * what its games have in common, and the games themselves – from the whole catalog, the current
 * library's marked. A company's games can be narrowed to developed or published. */
const { t, locale } = useI18n()
const { kind, termId } = useTermRoute()
const auth = useAuthStore()
const term = useTerm(kind, termId)
const { id: libraryId } = useCurrentLibrary()
const library = useLibrary(libraryId)
const owned = useOwned(libraryId)
const copies = (work: TermWork) => owned.data.value?.works.get(work.id) ?? 0

type Role = 'all' | 'developed' | 'published'
const role = ref<Role>('all')
watch(termId, () => (role.value = 'all'))

const allWorks = computed(() => termGames(term.data.value))
const roles = computed(() => {
  const data = term.data.value
  if (kind.value !== 'companies' || !data?.works.length || !data.published.length) return []
  return [
    { key: 'all' as const, count: allWorks.value.length },
    { key: 'developed' as const, count: data.works.length },
    { key: 'published' as const, count: data.published.length },
  ]
})
const works = computed(() => {
  const data = term.data.value
  if (role.value === 'developed') return data?.works ?? []
  return role.value === 'published' ? (data?.published ?? []) : allWorks.value
})

const platforms = computed(() => {
  const seen = new Map<string, TermWork['platforms'][number]>()
  for (const work of allWorks.value) for (const p of work.platforms) seen.set(p.id, p)
  return [...seen.values()].sort((a, b) => (a.release_year ?? 0) - (b.release_year ?? 0))
})
const years = computed(() => {
  const list = allWorks.value.map((w) => w.year).filter((y): y is number => !!y)
  if (!list.length) return ''
  const [first, last] = [Math.min(...list), Math.max(...list)]
  return first === last ? String(first) : `${first}–${last}`
})
/** A company's details: years and country as figures, seat, website, parent below. */
const details = computed(() => term.data.value?.company ?? null)
const lifetime = computed(() => {
  const d = details.value
  if (!d?.founded && !d?.dissolved) return ''
  return d.dissolved ? `${d.founded ?? '?'}–${d.dissolved}` : String(d.founded)
})
const facts = computed(() => [
  ...(lifetime.value
    ? [
        {
          key: 'founded',
          label: details.value?.dissolved ? t('terms.details.existed') : t('terms.details.founded'),
          value: lifetime.value,
        },
      ]
    : []),
  ...(details.value?.country
    ? [
        {
          key: 'country',
          label: t('terms.details.country'),
          value: countryName(details.value.country, locale.value),
        },
      ]
    : []),
])
/** "https://www.nintendo.co.jp/…" → "nintendo.co.jp" (the backend only stores http(s)). */
const websiteHost = computed(() =>
  (details.value?.website ?? '').replace(/^https?:\/\/(www\.)?/, '').replace(/[/?#].*$/, ''),
)
/** A franchise's series, as chips. */
const parts = computed(() =>
  (term.data.value?.parts ?? []).map((s) => ({ kind: 'series' as const, ...s })),
)
const subsidiaries = computed(() =>
  (details.value?.subsidiaries ?? []).map((s) => ({ kind: 'companies' as const, ...s })),
)
const ownedCount = computed(() => allWorks.value.filter((w) => copies(w) > 0).length)
const stats = computed(() => [
  ...facts.value,
  { key: 'games', label: t('terms.games'), value: allWorks.value.length },
  ...(years.value ? [{ key: 'years', label: t('terms.years'), value: years.value }] : []),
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
])

/** Where a company's or series' text can come from (Wikipedia, IGDB), if switched on. */
const describers = useDescribers(kind)
const describeTo = (source: string) => ({
  name: `${kind.value}-description`,
  params: { termId: termId.value, source },
})

const edit = computed(() => ({ name: `${kind.value}-edit`, params: { termId: termId.value } }))
const sources = computed(() => describers.value.map((d) => ({ ...d, to: describeTo(d.name) })))
</script>

<template>
  <TermPage :loaded="!!term.data.value" :error="term.isError.value" data-testid="TermView">
    <template v-if="term.data.value" #stage>
      <TermStage
        :title="term.data.value.name"
        :logo="term.data.value.image_url"
        :logo-tone="term.data.value.image_tone"
        :works="allWorks"
        :stats="stats"
        :back="termList(kind)"
        :menu-label="t('terms.actions')"
        testid="term"
      >
        <template #kicker>
          <RouterLink
            :to="termList(kind)"
            class="inline-flex items-center gap-1.5 hover:text-foreground"
          >
            <component :is="TERM_ICONS[kind]" class="size-3.5" />
            {{ t(`terms.${kind}.one`) }}
          </RouterLink>
        </template>
        <template v-if="auth.isAdmin" #menu>
          <DropdownMenuItem as-child>
            <RouterLink :to="edit" data-testid="term-edit">
              <Pencil class="size-4" /> {{ t('actions.edit') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem as-child>
            <RouterLink
              :to="{ name: `${kind}-merge`, params: { termId } }"
              data-testid="term-merge"
            >
              <Merge class="size-4" /> {{ t('terms.mergeMenu') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem v-for="s in sources" :key="s.name" as-child>
            <RouterLink :to="s.to" :data-testid="`term-describe-${s.name}`">
              <BookOpen class="size-4" />
              {{ t('terms.describe.menu', { source: s.label }) }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem v-if="describers.length" as-child>
            <RouterLink
              :to="{ name: `${kind}-image`, params: { termId } }"
              data-testid="term-choose-image"
            >
              <ImagePlus class="size-4" /> {{ t('terms.images.menu') }}
            </RouterLink>
          </DropdownMenuItem>
        </template>

        <ul
          v-if="details && (details.headquarters || websiteHost || details.parent)"
          class="flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted-foreground"
          data-testid="term-company"
        >
          <li v-if="details.headquarters" class="inline-flex items-center gap-1.5">
            <MapPin class="size-3.5" /> {{ details.headquarters }}
          </li>
          <li v-if="details.parent" class="inline-flex items-center gap-1.5">
            <Building2 class="size-3.5" />
            {{ t('terms.details.parent') }}
            <RouterLink
              :to="termPage('companies', details.parent.id)"
              class="text-foreground hover:underline"
              data-testid="term-parent"
            >
              {{ details.parent.name }}
            </RouterLink>
          </li>
          <li v-if="websiteHost">
            <a
              :href="details.website"
              target="_blank"
              rel="noopener noreferrer"
              class="inline-flex items-center gap-1.5 hover:text-foreground"
              data-testid="term-website"
            >
              <ExternalLink class="size-3.5" /> {{ websiteHost }}
            </a>
          </li>
        </ul>
        <p
          v-if="term.data.value.franchise"
          class="inline-flex items-center gap-1.5 text-sm text-muted-foreground"
          data-testid="term-franchise"
        >
          <Crown class="size-3.5" /> {{ t('terms.partOf') }}
          <RouterLink
            :to="termPage('franchises', term.data.value.franchise.id)"
            class="text-foreground hover:underline"
          >
            {{ term.data.value.franchise.name }}
          </RouterLink>
        </p>
        <div v-if="platforms.length" class="flex flex-wrap gap-1.5" data-testid="term-platforms">
          <PlatformBadge v-for="p in platforms" :key="p.id" :platform="p" />
        </div>
      </TermStage>
    </template>
    <template v-if="term.data.value">
      <TermText
        :text="term.data.value.description"
        :language="term.data.value.description_language"
        :edit="edit"
        :sources="sources"
        class="max-w-3xl"
        testid="term"
      />
      <TermSection :title="t('terms.series.title')" :terms="parts" data-testid="term-parts" />
      <TermSection
        :title="t('terms.details.subsidiaries')"
        :terms="subsidiaries"
        data-testid="term-subsidiaries"
      />
      <TermSection
        :title="t('terms.related')"
        :terms="term.data.value.related"
        data-testid="term-related"
      />
      <TermGames
        :key="termId"
        :works="works"
        :copies="copies"
        :library="library.data.value?.name"
        :any-owned="ownedCount > 0"
        :unused="t('terms.unused')"
        testid="term"
      >
        <div
          v-if="roles.length"
          class="inline-flex rounded-md border p-0.5"
          role="group"
          data-testid="term-roles"
        >
          <button
            v-for="r in roles"
            :key="r.key"
            type="button"
            :aria-pressed="role === r.key"
            :data-testid="`term-role-${r.key}`"
            :class="
              cn(
                'rounded-sm px-2 py-0.5 text-xs text-muted-foreground transition hover:text-foreground',
                role === r.key && 'bg-accent text-foreground',
              )
            "
            @click="role = r.key"
          >
            {{ t(`terms.role.${r.key}`) }}
            <span class="tabular font-mono text-[11px] opacity-70">{{ r.count }}</span>
          </button>
        </div>
      </TermGames>
    </template>
  </TermPage>
</template>
