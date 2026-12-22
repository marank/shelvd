<script setup lang="ts">
// Every account, for admins: who is there, who is admin, who is locked.
import { Plus } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { errorMessage } from '@/features/manage/composables/format'
import { useUsers } from '../composables/useUsers'

const { t, d } = useI18n()
const users = useUsers()
const router = useRouter()
const page = (userId: string) => ({ name: 'user-edit', params: { userId } })
const HEAD = 'font-mono text-[11px] tracking-wider text-muted-foreground uppercase'
</script>

<template>
  <div class="flex min-w-0 flex-1 flex-col" data-testid="UsersView">
    <header class="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3 md:px-6">
      <h1 class="text-lg font-semibold tracking-tight">{{ t('account.users.title') }}</h1>
      <Button as-child>
        <RouterLink :to="{ name: 'user-new' }" data-testid="user-new">
          <Plus /> {{ t('account.users.add') }}
        </RouterLink>
      </Button>
    </header>
    <div class="grid max-w-3xl gap-4 p-4 md:px-6">
      <div v-if="users.isPending.value" class="flex justify-center py-10">
        <Spinner class="size-6" />
      </div>
      <Alert v-else-if="users.error.value" variant="destructive">
        <AlertDescription>{{
          errorMessage(users.error.value, t('errors.generic'))
        }}</AlertDescription>
      </Alert>
      <div v-else class="overflow-hidden rounded-lg border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead :class="HEAD">{{ t('account.username') }}</TableHead>
              <TableHead :class="[HEAD, 'hidden sm:table-cell']">{{
                t('account.email')
              }}</TableHead>
              <TableHead :class="HEAD">{{ t('account.users.role') }}</TableHead>
              <TableHead :class="[HEAD, 'text-right']">{{
                t('account.users.lastLogin')
              }}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow
              v-for="user in users.data.value"
              :key="user.id"
              class="cursor-pointer"
              :class="!user.is_active && 'text-muted-foreground'"
              data-testid="user-row"
              @click="router.push(page(user.id))"
            >
              <TableCell class="max-w-40 truncate font-medium">
                <RouterLink :to="page(user.id)" class="hover:underline" @click.stop>
                  {{ user.username }}
                </RouterLink>
              </TableCell>
              <TableCell class="hidden max-w-56 truncate text-muted-foreground sm:table-cell">
                {{ user.email }}
              </TableCell>
              <TableCell>
                <span class="flex flex-wrap gap-1">
                  <Badge v-if="user.is_staff" variant="secondary">
                    {{ t('account.users.admin') }}
                  </Badge>
                  <Badge v-if="!user.is_active" variant="outline">
                    {{ t('account.users.locked') }}
                  </Badge>
                </span>
              </TableCell>
              <TableCell class="tabular text-right font-mono text-xs text-muted-foreground">
                {{ user.last_login ? d(new Date(user.last_login), 'short') : '–' }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
    </div>
  </div>
</template>
