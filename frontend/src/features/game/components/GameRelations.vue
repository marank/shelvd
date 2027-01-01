<script setup lang="ts">
// What the game is to others: of which one it is a remake, what is based on it, what a
// collection contains and which collections it is in. Nothing where there is nothing.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Work } from '@/api/types'

const props = defineProps<{ work: Work }>()
const { t } = useI18n()
const lists = computed(() =>
  [
    { key: 'basedOn', games: props.work.based_on ? [props.work.based_on] : [] },
    { key: 'parts', games: props.work.parts },
    { key: 'versions', games: props.work.versions },
    { key: 'partOf', games: props.work.part_of },
  ].filter((list) => list.games.length),
)
</script>

<template>
  <div v-if="lists.length" class="mb-6 grid gap-6 @3xl:grid-cols-2" data-testid="game-relations">
    <div v-for="list in lists" :key="list.key" :data-testid="`relation-${list.key}`">
      <p class="mb-2 font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
        {{ t(`game.relations.${list.key}`) }}
      </p>
      <ul class="divide-y text-sm">
        <li v-for="game in list.games" :key="game.id" class="py-1.5">
          <RouterLink
            :to="{ name: 'work', params: { workId: game.id } }"
            class="text-primary hover:underline"
            >{{ game.title }}</RouterLink
          >
          <span v-if="game.year" class="tabular ml-2 text-muted-foreground">{{ game.year }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>
