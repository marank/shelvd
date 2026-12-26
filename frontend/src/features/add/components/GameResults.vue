<script setup lang="ts">
// What the search found, a row per game. With one way to add it a tap adds the game, else it
// asks for the platform (or, on one platform, for the release).
import { Check, ChevronRight, Plus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import PlatformIcon from '@/components/app/PlatformIcon.vue'
import { Button } from '@/components/ui/button'
import type { Owned } from '@/features/library/composables/useOwned'
import type { Game, GameOption } from '../lib/games'

const props = defineProps<{ games: Game[]; owned?: Owned }>()
const emit = defineEmits<{ add: [option: GameOption] }>()
const { t } = useI18n()

const openKey = ref('')
const open = computed(() => props.games.find((g) => g.key === openKey.value) ?? null)
watch(
  () => props.games,
  () => {
    if (!open.value) openKey.value = ''
  },
)

const short = (o: GameOption) => o.platform.short_name || o.platform.name
const platformsOf = (game: Game) => [...new Set(game.options.map(short))]
/** Several releases for one platform: named by what sets them apart. */
const perPlatform = computed(() => (open.value ? platformsOf(open.value).length > 1 : false))

function label(option: GameOption, game: Game): string {
  if (game.options.filter((o) => o.platform.id === option.platform.id).length === 1)
    return short(option)
  if (!('release' in option.source)) return short(option)
  const { region, edition } = option.source.release
  return [perPlatform.value ? short(option) : '', t(`choices.region.${region}`), edition]
    .filter(Boolean)
    .join(' · ')
}

/** Of what would be added: the release if it is known, else the game. */
function isOwned(game: Game): boolean {
  if (!props.owned) return false
  const [only, ...others] = game.options
  if (only && !others.length)
    return 'release' in only.source && props.owned.releases.has(only.source.release.id)
  return !!game.workId && props.owned.works.has(game.workId)
}

function choose(game: Game) {
  const [only, ...others] = game.options
  if (only && !others.length) emit('add', only)
  else openKey.value = game.key
}
</script>

<template>
  <section v-if="open" class="grid gap-3 py-1" data-testid="game-options">
    <div class="flex items-center gap-3">
      <CoverImage fit="box" :src="open.cover" :title="open.title" class="w-12 shrink-0" />
      <div class="min-w-0 flex-1">
        <p class="font-medium break-words">{{ open.title }}</p>
        <p v-if="open.year" class="text-xs text-muted-foreground tabular-nums">{{ open.year }}</p>
      </div>
      <Button type="button" variant="ghost" size="sm" @click="openKey = ''">
        {{ t('add.results.other') }}
      </Button>
    </div>
    <p class="text-sm font-medium">
      {{ perPlatform ? t('add.results.platform') : t('add.results.release') }}
    </p>
    <div class="flex flex-wrap gap-2">
      <Button
        v-for="o in open.options"
        :key="o.key"
        type="button"
        variant="outline"
        class="pointer-coarse:h-11"
        data-testid="game-option"
        @click="emit('add', o)"
      >
        <PlatformIcon :platform="o.platform" fallback="symbol" class="size-5" />
        {{ label(o, open) }}
      </Button>
    </div>
  </section>
  <ul v-else class="divide-y">
    <li v-for="game in games" :key="game.key">
      <button
        type="button"
        class="flex w-full min-w-0 items-center gap-3 rounded-md py-2 text-left outline-none hover:bg-muted/50 focus-visible:ring-3 focus-visible:ring-ring/50"
        data-testid="game-row"
        @click="choose(game)"
      >
        <CoverImage fit="box" :src="game.cover" :title="game.title" class="w-12 shrink-0" />
        <span class="min-w-0 flex-1">
          <span class="block font-medium break-words">{{ game.title }}</span>
          <span class="line-clamp-2 text-xs text-muted-foreground">
            {{ [game.year, platformsOf(game).join(', ')].filter(Boolean).join(' · ') }}
          </span>
          <span
            v-if="isOwned(game)"
            class="flex items-center gap-1 text-xs text-success"
            data-testid="owned-hint"
          >
            <Check class="size-3.5 shrink-0" />{{ t('add.results.owned') }}
          </span>
        </span>
        <span
          v-if="game.options.length === 1"
          class="grid size-9 shrink-0 place-items-center rounded-lg bg-accent text-accent-foreground"
        >
          <Plus class="size-4" /><span class="sr-only">{{ t('actions.add') }}</span>
        </span>
        <ChevronRight v-else class="mr-2.5 size-4 shrink-0 text-muted-foreground" />
      </button>
    </li>
  </ul>
</template>
