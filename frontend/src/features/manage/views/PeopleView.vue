<script setup lang="ts">
import { Gamepad2, HandCoins, Pencil, Plus, Trash2, Users } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import type { Person } from '@/api/types'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import { useConfirm } from '@/components/app/useConfirm'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import EntryMenu from '@/components/browse/EntryMenu.vue'
import { localSource } from '@/components/browse/source'
import { useBrowse } from '@/components/browse/useBrowse'
import { Button } from '@/components/ui/button'
import { DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from '@/components/ui/empty'
import { groupItems } from '@/lib/groupItems'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import { usePeople } from '@/features/library/composables/useReference'
import TermMark from '@/features/terms/components/TermMark.vue'
import { usePersonMutations } from '../composables/usePersonMutations'

/** Who owns copies in this library or borrows them. */
const { t } = useI18n()
const route = useRoute()
const libraryId = computed(() => String(route.params.libraryId ?? ''))
const library = useLibrary(libraryId)
const editable = computed(() => canEdit(library.data.value?.role))
const people = usePeople(libraryId)

const itemsBy = (field: 'owner.name' | 'loan.to', person: Person) =>
  groupItems(libraryId.value, field, person.id)
const newPage = computed(() => ({ name: 'person-new', params: { libraryId: libraryId.value } }))
const editPage = (person: Person) => ({
  name: 'person-edit',
  params: { libraryId: libraryId.value, personId: person.id },
})

const source = localSource(
  {
    id: (person: Person) => person.id,
    title: (person) => person.name,
    titleKey: 'name',
    // Who may not change a person sees what they own.
    to: (person) => (editable.value ? editPage(person) : itemsBy('owner.name', person)),
  },
  () => ({
    name: { label: t('fields.name'), text: (person) => person.name },
    loans: {
      label: t('manage.people.lentItems'),
      text: ({ open_loans: n }) => (n ? t('manage.people.openLoans', { n }, n) : ''),
      cell: ({ open_loans: n }) => (n ? String(n) : ''),
      sort: (person) => person.open_loans ?? 0,
      mono: true,
      numeric: true,
    },
    email: { label: t('fields.email'), text: (person) => person.email, mono: true },
    notes: { label: t('fields.notes'), text: (person) => person.notes },
  }),
)
const browse = useBrowse({
  source,
  entries: people.data,
  list: 'people',
  layout: 'list',
  columns: 'auto',
  layouts: ['list', 'table'],
  words: (person) => `${person.email} ${person.notes}`,
})
const { groups, count, sort, layout, size, columns } = browse
/** Contact details and loans are for editors; the server doesn't send them to others. */
const fields = computed((): Parameters<typeof source.label>[0][] =>
  editable.value ? ['loans', 'email', 'notes'] : ['notes'],
)
const status = computed(() => t('manage.people.count', { n: count.value }, count.value))

const { remove } = usePersonMutations(libraryId)
const deleting = useConfirm(async (person: Person) => {
  await remove.mutateAsync(person.id)
  return t('manage.people.deleted', { name: person.name })
})
</script>

<template>
  <BrowsePage
    :title="t('manage.people.title')"
    :count="people.data.value && count"
    :status="status"
    :error="people.error.value"
    data-testid="PeopleView"
  >
    <template #path>{{ library.data.value?.name }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <Button v-if="editable" as-child size="sm">
          <RouterLink :to="newPage" data-testid="person-new">
            <Plus /> {{ t('manage.people.add') }}
          </RouterLink>
        </Button>
      </BrowseControls>
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="fields"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="people.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #picture="{ entry }">
        <TermMark :name="entry.name" :image-url="null" class="size-full" />
      </template>
      <template v-if="editable" #actions="{ entry }">
        <EntryMenu :label="t('manage.people.actions', { name: entry.name })">
          <DropdownMenuItem as-child>
            <RouterLink :to="itemsBy('owner.name', entry)" data-testid="person-owned">
              <Gamepad2 /> {{ t('manage.people.ownedItems') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem as-child>
            <RouterLink :to="itemsBy('loan.to', entry)" data-testid="person-lent">
              <HandCoins /> {{ t('manage.people.lentItems') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem as-child>
            <RouterLink :to="editPage(entry)" data-testid="person-edit">
              <Pencil /> {{ t('actions.edit') }}
            </RouterLink>
          </DropdownMenuItem>
          <DropdownMenuItem
            variant="destructive"
            data-testid="person-delete"
            @select="deleting.ask(entry)"
          >
            <Trash2 /> {{ t('actions.delete') }}
          </DropdownMenuItem>
        </EntryMenu>
      </template>
      <template #empty>
        <p v-if="people.data.value?.length" class="text-sm text-muted-foreground">
          {{ t('browse.nothingFound') }}
        </p>
        <Empty v-else class="mx-auto max-w-lg border" data-testid="people-empty">
          <EmptyHeader>
            <EmptyMedia variant="icon"><Users /></EmptyMedia>
            <EmptyTitle>{{ t('manage.people.emptyTitle') }}</EmptyTitle>
            <EmptyDescription>{{ t('manage.people.emptyHint') }}</EmptyDescription>
          </EmptyHeader>
          <EmptyContent v-if="editable">
            <Button as-child variant="outline">
              <RouterLink :to="newPage" data-testid="person-new-empty">
                <Plus /> {{ t('manage.people.add') }}
              </RouterLink>
            </Button>
          </EmptyContent>
        </Empty>
      </template>
    </BrowseCollection>

    <template #aside>
      <ConfirmDialog
        v-model:open="deleting.open"
        :title="t('manage.people.deleteTitle', { name: deleting.entry?.name ?? '' })"
        :description="t('manage.people.deleteHint')"
        :busy="deleting.busy"
        :error="deleting.error"
        @confirm="deleting.confirm"
      />
    </template>
  </BrowsePage>
</template>
