<script setup lang="ts">
// An AI client asks to be let in (OAuth): it sent the browser here with its request in
// the address. The page says who asks – by the host its description lies on, the part
// nobody else can claim – and where the browser goes afterwards, lets the person pick
// libraries, and sends the browser back to the client with the answer.
import { ShieldCheck } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Spinner } from '@/components/ui/spinner'
import { useLibraries } from '@/features/library/composables/useLibraries'
import { errorMessage } from '@/features/manage/composables/format'
import { browser } from '@/lib/browser'
import { useConnect } from '../composables/useConnections'

const { t } = useI18n()
const { fullPath } = useRoute()
const { asked, answer } = useConnect(
  fullPath.includes('?') ? fullPath.slice(fullPath.indexOf('?')) : '',
)
const libraries = useLibraries()
const client = computed(() => asked.data.value?.client ?? null)
const picked = ref<string[]>([])
const error = ref('')
/** The browser is on its way to the client: nothing more to press. */
const leaving = ref(false)

function leave(url: string) {
  leaving.value = true
  browser.go(url)
}
watch(
  () => asked.data.value,
  (value) => {
    if (!value) return
    // A request the client has to hear is wrong: straight back, nothing to decide.
    if (value.redirect) leave(value.redirect)
    else picked.value = [...(value.library_ids ?? [])]
  },
  { immediate: true },
)
const toggle = (id: string, on: boolean) =>
  (picked.value = on ? [...picked.value, id] : picked.value.filter((l) => l !== id))

async function decide(allow: boolean) {
  error.value = ''
  try {
    const { redirect } = await answer.mutateAsync({ allow, library_ids: picked.value })
    leave(redirect)
  } catch (e) {
    error.value = errorMessage(e, t('errors.generic'))
  }
}
const busy = computed(() => answer.isPending.value || leaving.value)
const label = 'font-mono text-[11px] uppercase tracking-wider text-muted-foreground'
</script>

<template>
  <Card data-testid="ConnectView">
    <div v-if="asked.isPending.value || (leaving && !client)" class="flex justify-center py-10">
      <Spinner class="size-6" />
    </div>
    <CardContent v-else-if="!client">
      <Alert variant="destructive">
        <AlertDescription data-testid="connect-refused">
          {{ errorMessage(asked.error.value, t('assistant.connect.failed')) }}
        </AlertDescription>
      </Alert>
    </CardContent>
    <template v-else>
      <CardHeader>
        <CardTitle class="flex items-center gap-2">
          <ShieldCheck class="size-5 shrink-0 text-muted-foreground" />
          {{ t('assistant.connect.title', { name: client.name }) }}
        </CardTitle>
        <CardDescription>{{ t('assistant.connect.text') }}</CardDescription>
      </CardHeader>
      <CardContent class="grid gap-4">
        <dl class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-1 text-sm">
          <dt :class="label">{{ t('assistant.connect.from') }}</dt>
          <dd class="font-mono text-xs break-all" data-testid="connect-host">{{ client.host }}</dd>
          <dt :class="label">{{ t('assistant.connect.backTo') }}</dt>
          <dd class="font-mono text-xs break-all" data-testid="connect-back">
            {{ client.local ? t('assistant.connect.thisComputer') : client.redirect_host }}
          </dd>
        </dl>
        <fieldset v-if="(libraries.data.value ?? []).length > 1" class="grid gap-2">
          <legend :class="[label, 'mb-2']">{{ t('assistant.new.libraries') }}</legend>
          <label
            v-for="library in libraries.data.value ?? []"
            :key="library.id"
            class="flex items-center gap-2 text-sm"
          >
            <Checkbox
              :model-value="picked.includes(library.id)"
              :data-testid="`connect-library-${library.id}`"
              @update:model-value="(on) => toggle(library.id, on === true)"
            />
            {{ library.name }}
          </label>
          <p class="text-xs text-muted-foreground">{{ t('assistant.connect.librariesText') }}</p>
        </fieldset>
        <Alert v-if="error" variant="destructive">
          <AlertDescription data-testid="connect-error">{{ error }}</AlertDescription>
        </Alert>
        <div class="grid grid-cols-2 gap-2">
          <Button
            type="button"
            variant="outline"
            :disabled="busy"
            data-testid="connect-deny"
            @click="decide(false)"
          >
            {{ t('assistant.connect.deny') }}
          </Button>
          <Button type="button" :disabled="busy" data-testid="connect-allow" @click="decide(true)">
            <Spinner v-if="busy" />
            {{ t('assistant.connect.allow') }}
          </Button>
        </div>
      </CardContent>
    </template>
  </Card>
</template>
