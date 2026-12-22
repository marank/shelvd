<script setup lang="ts">
// Your access for AI clients: the address of the MCP endpoint and the tokens that let a
// client read your collection as you. A token's secret is shown once, right after it was
// made; later only its last characters tell them apart.
import { Copy, KeyRound, Plug, Plus, Trash2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Spinner } from '@/components/ui/spinner'
import type { AccessToken, Connection } from '@/api/types'
import { errorMessage } from '@/features/manage/composables/format'
import { fresh, useAccessTokens } from '../composables/useAccessTokens'
import { useConnections } from '../composables/useConnections'

const { t, d } = useI18n()
const { tokens, remove } = useAccessTokens()
const rows = computed(() => tokens.data.value?.tokens ?? [])
const enabled = computed(() => tokens.data.value?.enabled ?? false)
/** Clients may sign in (OAuth): the address is all they need. */
const signIn = computed(() => tokens.data.value?.sign_in ?? false)
const { connections, disconnect } = useConnections()
const connected = computed(() => connections.data.value ?? [])
const address = `${window.location.origin}/api/mcp`
/** Ready to paste into a terminal, for the token made just now. */
const command = computed(() =>
  fresh.value
    ? `claude mcp add --transport http shelvd ${address} --header "Authorization: Bearer ${fresh.value.secret}"`
    : '',
)

async function copy(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    toast.success(t('actions.copied'))
  } catch {
    toast.error(t('assistant.copyFailed'))
  }
}
const when = (value: string) => d(new Date(value), 'short')

const removing = ref<AccessToken | null>(null)
const removeError = ref('')
const removeOpen = computed({
  get: () => !!removing.value,
  set: (open) => {
    if (!open) removing.value = null
  },
})
async function confirmRemove() {
  const token = removing.value
  if (!token) return
  try {
    await remove.mutateAsync(token.id)
    toast.success(t('assistant.removed', { name: token.name }))
    removing.value = null
  } catch (e) {
    removeError.value = errorMessage(e, t('errors.generic'))
  }
}
const leaving = ref<Connection | null>(null)
const leaveError = ref('')
const leaveOpen = computed({
  get: () => !!leaving.value,
  set: (open) => {
    if (!open) leaving.value = null
  },
})
async function confirmLeave() {
  const connection = leaving.value
  if (!connection) return
  try {
    await disconnect.mutateAsync(connection.id)
    toast.success(t('assistant.connections.removed', { name: connection.name }))
    leaving.value = null
  } catch (e) {
    leaveError.value = errorMessage(e, t('errors.generic'))
  }
}
const label = 'font-mono text-[11px] uppercase tracking-wider text-muted-foreground'
</script>

<template>
  <div class="flex min-w-0 flex-1 flex-col" data-testid="AccessView">
    <header class="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3 md:px-6">
      <div class="min-w-0">
        <h1 class="text-lg font-semibold tracking-tight">{{ t('assistant.title') }}</h1>
        <p class="text-sm text-muted-foreground">{{ t('assistant.subtitle') }}</p>
      </div>
      <Button v-if="enabled" as-child>
        <RouterLink :to="{ name: 'assistant-access-new' }" data-testid="token-new">
          <Plus /> {{ t('assistant.add') }}
        </RouterLink>
      </Button>
    </header>

    <div class="grid max-w-3xl gap-6 p-4 md:px-6">
      <div v-if="tokens.isPending.value" class="flex justify-center py-10">
        <Spinner class="size-6" />
      </div>
      <template v-else>
        <Alert v-if="!enabled" data-testid="access-closed">
          <AlertDescription>{{ t('assistant.closed') }}</AlertDescription>
        </Alert>

        <Alert v-if="fresh" data-testid="token-secret">
          <KeyRound class="size-4" />
          <AlertTitle>{{ t('assistant.secretTitle') }}</AlertTitle>
          <AlertDescription class="grid gap-3">
            <p>{{ t('assistant.secretText') }}</p>
            <div class="flex items-center gap-2">
              <code
                class="min-w-0 flex-1 rounded-md border bg-muted px-2 py-1.5 text-xs break-all"
                >{{ fresh.secret }}</code
              >
              <Button
                type="button"
                variant="outline"
                size="sm"
                data-testid="copy-secret"
                @click="copy(fresh.secret)"
              >
                <Copy class="size-4" /> {{ t('assistant.copy') }}
              </Button>
            </div>
            <p>{{ t('assistant.commandText') }}</p>
            <div class="flex items-start gap-2">
              <code
                class="min-w-0 flex-1 rounded-md border bg-muted px-2 py-1.5 text-xs break-all"
                data-testid="connect-command"
                >{{ command }}</code
              >
              <Button type="button" variant="outline" size="sm" @click="copy(command)">
                <Copy class="size-4" /> {{ t('assistant.copy') }}
              </Button>
            </div>
          </AlertDescription>
        </Alert>

        <section class="grid gap-2">
          <h2 :class="label">{{ t('assistant.address') }}</h2>
          <div class="flex items-center gap-2">
            <code
              class="min-w-0 flex-1 rounded-md border bg-card px-2 py-1.5 text-xs break-all"
              data-testid="mcp-address"
              >{{ address }}</code
            >
            <Button type="button" variant="outline" size="sm" @click="copy(address)">
              <Copy class="size-4" /> {{ t('assistant.copy') }}
            </Button>
          </div>
          <p class="text-sm text-muted-foreground">
            {{ signIn ? t('assistant.addressSignIn') : t('assistant.addressText') }}
          </p>
        </section>

        <section v-if="signIn || connected.length" class="grid gap-2">
          <h2 :class="label">{{ t('assistant.connections.title') }}</h2>
          <p
            v-if="!connected.length"
            class="text-sm text-muted-foreground"
            data-testid="connections-empty"
          >
            {{ t('assistant.connections.empty') }}
          </p>
          <ul v-else class="divide-y overflow-hidden rounded-lg border bg-card">
            <li
              v-for="connection in connected"
              :key="connection.id"
              class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3"
              data-testid="connection"
            >
              <Plug class="size-4 shrink-0 text-muted-foreground" />
              <div class="min-w-0 flex-1">
                <p class="truncate text-sm font-medium">
                  {{ connection.name }}
                  <span class="font-mono text-xs font-normal text-muted-foreground">
                    {{ connection.host }}
                  </span>
                </p>
                <p class="text-xs text-muted-foreground">
                  {{
                    connection.libraries.length
                      ? connection.libraries.map((library) => library.name).join(', ')
                      : t('assistant.allLibraries')
                  }}
                  ·
                  {{
                    connection.last_used_at
                      ? t('assistant.lastUsed', { time: when(connection.last_used_at) })
                      : t('assistant.neverUsed')
                  }}
                </p>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                :aria-label="t('assistant.connections.remove', { name: connection.name })"
                data-testid="connection-remove"
                @click="((leaving = connection), (leaveError = ''))"
              >
                <Trash2 class="size-4" />
              </Button>
            </li>
          </ul>
        </section>

        <section class="grid gap-2">
          <h2 :class="label">{{ t('assistant.tokens') }}</h2>
          <Empty v-if="!rows.length" class="border" data-testid="tokens-empty">
            <EmptyHeader>
              <EmptyMedia variant="icon"><KeyRound /></EmptyMedia>
              <EmptyTitle>{{ t('assistant.emptyTitle') }}</EmptyTitle>
              <EmptyDescription>{{ t('assistant.emptyHint') }}</EmptyDescription>
            </EmptyHeader>
          </Empty>
          <ul v-else class="divide-y overflow-hidden rounded-lg border bg-card">
            <li
              v-for="token in rows"
              :key="token.id"
              class="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3"
              data-testid="token"
            >
              <div class="min-w-0 flex-1">
                <p class="truncate text-sm font-medium">
                  {{ token.name }}
                  <span class="tabular font-mono text-xs font-normal text-muted-foreground">
                    …{{ token.hint }}
                  </span>
                </p>
                <p class="text-xs text-muted-foreground">
                  {{
                    token.libraries.length
                      ? token.libraries.map((library) => library.name).join(', ')
                      : t('assistant.allLibraries')
                  }}
                  ·
                  {{
                    token.last_used_at
                      ? t('assistant.lastUsed', { time: when(token.last_used_at) })
                      : t('assistant.neverUsed')
                  }}
                </p>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                :aria-label="t('assistant.remove', { name: token.name })"
                data-testid="token-remove"
                @click="((removing = token), (removeError = ''))"
              >
                <Trash2 class="size-4" />
              </Button>
            </li>
          </ul>
        </section>

        <p class="text-sm text-muted-foreground">{{ t('assistant.whatItReads') }}</p>
      </template>
    </div>
  </div>
  <ConfirmDialog
    v-model:open="removeOpen"
    :title="t('assistant.removeTitle', { name: removing?.name ?? '' })"
    :description="t('assistant.removeText')"
    :confirm-label="t('actions.delete')"
    :busy="remove.isPending.value"
    :error="removeError"
    @confirm="confirmRemove"
  />
  <ConfirmDialog
    v-model:open="leaveOpen"
    :title="t('assistant.connections.removeTitle', { name: leaving?.name ?? '' })"
    :description="t('assistant.connections.removeText')"
    :confirm-label="t('assistant.connections.disconnect')"
    :busy="disconnect.isPending.value"
    :error="leaveError"
    @confirm="confirmLeave"
  />
</template>
