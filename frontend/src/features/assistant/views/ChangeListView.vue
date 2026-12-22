<script setup lang="ts">
// Every proposal of an AI client, also those whose link got lost: waiting and applied ones.
import { ChevronRight, ListTodo } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Spinner } from '@/components/ui/spinner'
import type { ChangeSummary } from '@/api/types'
import { errorMessage } from '@/features/manage/composables/format'
import CoverImage from '@/components/app/CoverImage.vue'
import { useChangeSets } from '../composables/useChangeSet'
import { useChangeValues } from '../composables/useChangeValues'

const { t, d } = useI18n()
const { label } = useChangeValues()
const sets = useChangeSets()
const groups = computed(() =>
  (['open', 'applied'] as const)
    .map((status) => ({
      status,
      rows: (sets.data.value ?? []).filter((row) => row.status === status),
    }))
    .filter((group) => group.rows.length),
)

const names = (row: ChangeSummary) =>
  [row.view && `${t('assistant.changes.view.new')}: ${row.view}`, ...row.games.map((g) => g.title)]
    .filter(Boolean)
    .join(', ') || t('assistant.changes.nothing')
const about = (row: ChangeSummary) =>
  [
    row.total && t('assistant.changes.count', { n: row.total }, row.total),
    row.library,
    d(new Date(row.applied_at ?? row.created_at), 'short'),
  ]
    .filter(Boolean)
    .join(' · ')
</script>

<template>
  <div class="flex min-w-0 flex-1 flex-col" data-testid="ChangeListView">
    <header class="border-b px-4 py-3 md:px-6">
      <h1 class="text-lg font-semibold tracking-tight">{{ t('assistant.changes.title') }}</h1>
      <p class="text-sm text-muted-foreground">{{ t('assistant.changes.subtitle') }}</p>
    </header>
    <div class="grid max-w-4xl gap-6 p-4 md:px-6">
      <div v-if="sets.isPending.value" class="flex justify-center py-10">
        <Spinner class="size-6" />
      </div>
      <Alert v-else-if="!sets.data.value" variant="destructive">
        <AlertDescription>{{
          errorMessage(sets.error.value, t('errors.generic'))
        }}</AlertDescription>
      </Alert>
      <Empty v-else-if="!groups.length" class="border" data-testid="change-sets-empty">
        <EmptyHeader>
          <EmptyMedia variant="icon"><ListTodo /></EmptyMedia>
          <EmptyTitle>{{ t('assistant.changes.emptyTitle') }}</EmptyTitle>
          <EmptyDescription>{{ t('assistant.changes.emptyHint') }}</EmptyDescription>
        </EmptyHeader>
      </Empty>
      <section
        v-for="group in groups"
        :key="group.status"
        class="grid min-w-0 gap-2"
        :data-testid="`change-sets-${group.status}`"
      >
        <h2 class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
          {{
            t(group.status === 'open' ? 'assistant.changes.waiting' : 'assistant.changes.applied')
          }}
        </h2>
        <ul class="grid gap-2">
          <li v-for="row in group.rows" :key="row.id" class="min-w-0">
            <RouterLink
              :to="{ name: 'assistant-change-set', params: { changeSetId: row.id } }"
              class="flex items-center gap-4 rounded-lg border bg-card p-3 transition-colors hover:bg-accent"
              data-testid="change-set"
            >
              <span v-if="row.games.length" class="flex shrink-0 -space-x-3">
                <CoverImage
                  v-for="(game, index) in row.games"
                  :key="index"
                  :src="game.cover_url"
                  :title="game.title"
                  fit="box"
                  class="w-12 border bg-card shadow-sm max-sm:nth-[n+3]:hidden"
                />
              </span>
              <span class="grid min-w-0 flex-1 gap-1">
                <span class="flex min-w-0 items-baseline gap-1.5 text-sm font-medium">
                  <span class="truncate">{{ names(row) }}</span>
                  <span
                    v-if="row.more_games"
                    class="tabular shrink-0 font-mono text-xs text-muted-foreground"
                    >+{{ row.more_games }}</span
                  >
                </span>
                <span v-if="row.fields.length" class="flex flex-wrap gap-1">
                  <span
                    v-for="field in row.fields"
                    :key="field"
                    class="rounded-md border px-1.5 py-0.5 text-xs text-muted-foreground"
                    >{{ label(field) }}</span
                  >
                </span>
                <span class="text-xs text-muted-foreground">{{ about(row) }}</span>
              </span>
              <ChevronRight class="size-4 shrink-0 text-muted-foreground" />
            </RouterLink>
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>
