<script setup lang="ts">
import { Handshake, Trash2, Undo2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import type { Loan } from '@/api/types'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { useConfirm } from '@/components/app/useConfirm'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import EntryMenu from '@/components/browse/EntryMenu.vue'
import { useBrowse } from '@/components/browse/useBrowse'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Input } from '@/components/ui/input'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { useUiStore, type Layout } from '@/stores/ui'
import { todayIso } from '../composables/format'
import { useLoanMutations, useLoans } from '../composables/useLoans'
import { useLoanSource } from '../composables/useLoanSource'

/** What is lent out and what came back. */
const { t, n } = useI18n()
const route = useRoute()
const ui = useUiStore()
const libraryId = computed(() => String(route.params.libraryId ?? ''))
const library = useLibrary(libraryId)
const editable = computed(() => canEdit(library.data.value?.role))

const open = useLoans(libraryId, true)
const history = useLoans(libraryId, false)
const loans = computed(
  () => open.data.value && history.data.value && [...open.data.value, ...history.data.value],
)

const { source, platformOf, stageOf } = useLoanSource()
const browse = useBrowse({
  source,
  entries: loans,
  list: 'loans',
  section: 'stage',
  sort: '-lent',
  layout: 'list',
  words: (loan) =>
    [loan.borrower.name, loan.platform, platformOf(loan).name, source.text('stage', loan)].join(
      ' ',
    ),
})
const { groups, count, sort, section, layout, size, columns } = browse
const FIELDS: Record<Layout, Parameters<typeof source.label>[0][]> = {
  grid: ['borrower', 'due'],
  // What matters first: a phone has no room for all of it.
  list: ['due', 'borrower', 'returned', 'lent'],
  table: ['platform', 'borrower', 'lent', 'due', 'returned'],
}
/** How many are out, and how many of them too long. */
const status = computed(() => {
  const out = open.data.value ?? []
  const late = out.filter((loan) => loan.overdue).length
  return [
    `${n(out.length)} ${t('manage.loans.openCount', out.length)}`,
    late && `${n(late)} ${t('manage.loans.overdueCount', late)}`,
  ]
    .filter(Boolean)
    .join(' · ')
})

const { markReturned, remove } = useLoanMutations(libraryId)
const returnDate = ref('')
const returning = useConfirm(async (loan: Loan) => {
  await markReturned.mutateAsync({ id: loan.id, returnedOn: returnDate.value })
  return t('manage.loans.returned', { title: loan.item_title })
})
function startReturn(loan: Loan) {
  returnDate.value = todayIso()
  returning.ask(loan)
}
const deleting = useConfirm(async (loan: Loan) => {
  await remove.mutateAsync(loan.id)
  return t('manage.loans.deleted')
})
</script>

<template>
  <BrowsePage
    :title="t('manage.loans.title')"
    :count="loans && count"
    :status="status"
    :error="open.error.value ?? history.error.value"
    data-testid="LoansView"
  >
    <template #path>{{ library.data.value?.name }}</template>
    <template #controls><BrowseControls :source="source" :browse="browse" /></template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="FIELDS[layout]"
      :layout="layout"
      :size="size"
      :columns="columns"
      actions-class="w-28 sm:w-60"
      :pending="!loans"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #overlay="{ entry }">
        <span v-if="ui.coverBadges" class="absolute bottom-1.5 left-1.5">
          <PlatformBadge :platform="platformOf(entry)" />
        </span>
      </template>
      <template #badge="{ entry }">
        <PlatformBadge :platform="platformOf(entry)" class="shrink-0" />
        <!-- Unless its section says so. -->
        <Badge
          v-if="section !== 'stage' && stageOf(entry) === 'overdue'"
          variant="destructive"
          class="shrink-0"
        >
          {{ t('manage.loans.overdue') }}
        </Badge>
      </template>
      <template #cell="{ entry, field, text }">
        <span
          :class="field === 'due' && stageOf(entry) === 'overdue' && 'font-medium text-destructive'"
          >{{ text || '—' }}</span
        >
      </template>
      <template v-if="editable" #actions="{ entry, place }">
        <div class="flex shrink-0 items-center justify-end gap-1">
          <Button
            v-if="!entry.returned_on && place !== 'tile'"
            variant="outline"
            size="sm"
            data-testid="loan-return"
            @click="startReturn(entry)"
          >
            <Undo2 />
            <span class="max-sm:sr-only">{{ t('manage.loans.markReturned') }}</span>
          </Button>
          <EntryMenu :label="t('manage.loans.actions', { title: entry.item_title })">
            <DropdownMenuItem
              v-if="!entry.returned_on && place === 'tile'"
              data-testid="loan-return"
              @select="startReturn(entry)"
            >
              <Undo2 /> {{ t('manage.loans.markReturned') }}
            </DropdownMenuItem>
            <DropdownMenuItem
              variant="destructive"
              data-testid="loan-delete"
              @select="deleting.ask(entry)"
            >
              <Trash2 /> {{ t('actions.delete') }}
            </DropdownMenuItem>
          </EntryMenu>
        </div>
      </template>
      <template #empty>
        <p v-if="loans?.length" class="text-sm text-muted-foreground">
          {{ t('browse.nothingFound') }}
        </p>
        <Empty v-else class="mx-auto max-w-lg border" data-testid="loans-empty">
          <EmptyHeader>
            <EmptyMedia variant="icon"><Handshake /></EmptyMedia>
            <EmptyTitle>{{ t('manage.loans.emptyOpen') }}</EmptyTitle>
            <EmptyDescription>{{ t('manage.loans.emptyHint') }}</EmptyDescription>
          </EmptyHeader>
        </Empty>
      </template>
    </BrowseCollection>

    <template #aside>
      <ConfirmDialog
        v-model:open="returning.open"
        :title="t('manage.loans.returnedOn')"
        :description="returning.entry?.item_title"
        :confirm-label="t('actions.confirm')"
        :busy="returning.busy"
        :error="returning.error"
        harmless
        @confirm="returning.confirm"
      >
        <Input
          v-model="returnDate"
          type="date"
          :aria-label="t('manage.loans.returnedOn')"
          data-testid="return-date"
          @keydown.enter.prevent="returning.confirm"
        />
      </ConfirmDialog>
      <ConfirmDialog
        v-model:open="deleting.open"
        :title="t('manage.loans.deleteTitle')"
        :description="t('manage.loans.deleteHint', { title: deleting.entry?.item_title ?? '' })"
        :busy="deleting.busy"
        :error="deleting.error"
        @confirm="deleting.confirm"
      />
    </template>
  </BrowsePage>
</template>
