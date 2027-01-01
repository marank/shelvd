<script setup lang="ts">
// Every account, for admins: who is there, who is admin, who is locked.
import { Plus } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { components } from '@/api/schema'
import BrowseCollection from '@/components/browse/BrowseCollection.vue'
import BrowseControls from '@/components/browse/BrowseControls.vue'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import { localSource } from '@/components/browse/source'
import { useBrowse } from '@/components/browse/useBrowse'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import TermMark from '@/features/terms/components/TermMark.vue'
import type { Layout } from '@/stores/ui'
import { useUsers } from '../composables/useUsers'

type Account = components['schemas']['AccountOut']

const { t, d } = useI18n()
const users = useUsers()
const lastLogin = (user: Account) => (user.last_login ? d(new Date(user.last_login), 'short') : '')
const source = localSource(
  {
    id: (user: Account) => user.id,
    title: (user) => user.username,
    titleKey: 'username',
    to: (user) => ({ name: 'user-edit', params: { userId: user.id } }),
  },
  () => ({
    username: { label: t('account.username'), text: (user) => user.username },
    email: { label: t('account.email'), text: (user) => user.email },
    role: {
      label: t('account.users.role'),
      text: (user) =>
        [user.is_staff && t('account.users.admin'), !user.is_active && t('account.users.locked')]
          .filter(Boolean)
          .join(', '),
    },
    lastLogin: {
      label: t('account.users.lastLogin'),
      text: (user) => lastLogin(user) && `${t('account.users.lastLogin')} ${lastLogin(user)}`,
      cell: lastLogin,
      sort: (user) => user.last_login,
      mono: true,
    },
  }),
)
const browse = useBrowse({
  source,
  entries: users.data,
  list: 'users',
  layout: 'list',
  columns: 'auto',
  layouts: ['list', 'table'],
  words: (user) => `${user.email} ${source.text('role', user)}`,
})
const { groups, count, sort, layout, size, columns } = browse
const FIELDS: Partial<Record<Layout, Parameters<typeof source.label>[0][]>> = {
  list: ['email', 'lastLogin'],
  table: ['email', 'role', 'lastLogin'],
}
const status = computed(() => t('account.users.count', { n: count.value }, count.value))
</script>

<template>
  <BrowsePage
    :title="t('account.users.title')"
    :count="users.data.value && count"
    :status="status"
    :error="users.error.value"
    data-testid="UsersView"
  >
    <template #path>{{ t('nav.manage') }}</template>
    <template #controls>
      <BrowseControls :source="source" :browse="browse">
        <Button as-child size="sm">
          <RouterLink :to="{ name: 'user-new' }" data-testid="user-new">
            <Plus /> {{ t('account.users.add') }}
          </RouterLink>
        </Button>
      </BrowseControls>
    </template>

    <BrowseCollection
      :source="source"
      :groups="groups"
      :fields="FIELDS[layout] ?? []"
      :layout="layout"
      :size="size"
      :columns="columns"
      :pending="users.isPending.value"
      :sort="sort"
      @sort-by="browse.sortBy"
      @toggle="browse.toggle"
    >
      <template #picture="{ entry }">
        <TermMark :name="entry.username" :image-url="null" class="size-full" />
      </template>
      <template #badge="{ entry }">
        <Badge v-if="entry.is_staff" variant="secondary">{{ t('account.users.admin') }}</Badge>
        <Badge v-if="!entry.is_active" variant="outline">{{ t('account.users.locked') }}</Badge>
      </template>
      <template #empty>
        <p class="text-sm text-muted-foreground">{{ t('browse.nothingFound') }}</p>
      </template>
    </BrowseCollection>
  </BrowsePage>
</template>
