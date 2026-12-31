<script setup lang="ts">
// Admins check what people entered themselves: games and releases typed in by hand and
// barcodes assigned while adding. Everything is usable already; approving only marks it.
import { Barcode, Check, Disc3, Gamepad2, Trash2 } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { components } from '@/api/schema'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import EntryMenu from '@/components/browse/EntryMenu.vue'
import { localSource } from '@/components/browse/source'
import { useBrowse } from '@/components/browse/useBrowse'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import type { Layout } from '@/stores/ui'
import { useReviewActions, useReviewQueue } from '../composables/useReview'

type Entry = components['schemas']['ReviewEntryOut']

const { t, d, n } = useI18n()
const queue = useReviewQueue()
const { approve, removeBarcode } = useReviewActions()
const entries = computed(() => queue.data.value?.entries)
const ICONS = { work: Gamepad2, release: Disc3, barcode: Barcode }

const source = localSource(
  {
    id: (entry: Entry) => `${entry.kind}:${entry.id}`,
    title: (entry) => entry.title,
    titleKey: 'title',
    to: (entry) =>
      entry.release_id
        ? { name: 'release', params: { releaseId: entry.release_id } }
        : { name: 'work', params: { workId: entry.work_id } },
  },
  () => ({
    title: { label: t('fields.title'), text: (entry) => entry.title },
    kind: {
      label: t('review.kind'),
      text: ({ kind }) => t(`review.kinds.${kind}`),
      group: ({ kind }) => ({ key: kind, label: t(`review.kinds.${kind}`) }),
    },
    detail: { label: t('review.detail'), text: (entry) => entry.detail },
    by: {
      label: t('review.createdBy'),
      text: (entry) => entry.created_by ?? t('review.unknown'),
      group: ({ created_by: by }) => ({ key: by ?? '', label: by ?? t('review.unknown') }),
    },
    created: {
      label: t('review.createdAt'),
      text: (entry) => d(new Date(entry.created_at), 'short'),
      sort: (entry) => entry.created_at,
      mono: true,
    },
    copies: {
      label: t('review.copiesTitle'),
      text: ({ copies }) => t('review.copies', { n: copies }, copies),
      cell: ({ copies }) => n(copies),
      sort: (entry) => entry.copies,
      mono: true,
      numeric: true,
    },
  }),
)
const browse = useBrowse({
  source,
  entries,
  list: 'review',
  sort: 'created',
  layout: 'list',
  layouts: ['list', 'table'],
  words: (entry) => `${source.text('kind', entry)} ${entry.detail} ${source.text('by', entry)}`,
})
const { groups, count, sort, layout, size, columns } = browse
const FIELDS: Partial<Record<Layout, Parameters<typeof source.label>[0][]>> = {
  list: ['kind', 'detail', 'by', 'created', 'copies'],
  table: ['kind', 'detail', 'by', 'created', 'copies'],
}
const status = computed(() => t('review.count', { n: count.value }, count.value))

const approveOne = (entry: Entry) => approve.mutate({ [`${entry.kind}s`]: [entry.id] })
/** Those a search found, not what it hides. */
function approveAll() {
  const shown = groups.value.flatMap((group) => group.entries)
  const pick = (kind: Entry['kind']) => shown.filter((e) => e.kind === kind).map((e) => e.id)
  approve.mutate({ works: pick('work'), releases: pick('release'), barcodes: pick('barcode') })
}
const failed = computed(() => approve.error.value ?? removeBarcode.error.value)
</script>

<template>
  <BrowsePage
    :title="t('review.title')"
    :count="entries && count"
    :status="status"
    :error="queue.error.value"
    data-testid="review-view"
  >
    <template #path>{{ t('nav.catalog') }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <Button
          v-if="count > 1"
          size="sm"
          :disabled="approve.isPending.value"
          data-testid="approve-all"
          @click="approveAll"
        >
          <Check /> {{ t('review.approveAll') }}
        </Button>
      </BrowseControls>
    </template>

    <Alert v-if="failed" variant="destructive">
      <AlertDescription>{{ failed.message }}</AlertDescription>
    </Alert>
    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="FIELDS[layout] ?? []"
      :layout="layout"
      :size="size"
      :columns="columns"
      actions-class="w-28 sm:w-44"
      :pending="queue.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #picture="{ entry }">
        <span class="grid size-full place-items-center rounded-md border text-muted-foreground">
          <component :is="ICONS[entry.kind]" class="size-4" />
        </span>
      </template>
      <template #actions="{ entry }">
        <div class="flex shrink-0 items-center justify-end gap-1">
          <Button
            variant="outline"
            size="sm"
            :disabled="approve.isPending.value"
            data-testid="approve"
            @click="approveOne(entry)"
          >
            <Check /> <span class="max-sm:sr-only">{{ t('review.approve') }}</span>
          </Button>
          <EntryMenu
            v-if="entry.kind === 'barcode'"
            :label="t('review.actions', { title: entry.title })"
          >
            <DropdownMenuItem
              variant="destructive"
              :disabled="removeBarcode.isPending.value"
              data-testid="remove-barcode"
              @select="removeBarcode.mutate(entry.id)"
            >
              <Trash2 /> {{ t('review.removeBarcode') }}
            </DropdownMenuItem>
          </EntryMenu>
        </div>
      </template>
      <template #empty>
        <p class="text-sm text-muted-foreground" data-testid="review-empty">
          {{ entries?.length ? t('browse.nothingFound') : t('review.empty') }}
        </p>
      </template>
    </BrowseCollection>
    <p v-if="count" class="text-xs text-muted-foreground">{{ t('review.hint') }}</p>
  </BrowsePage>
</template>
