<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { errorMessage } from '@/features/manage/composables/format'
import { useAuthStore } from '@/stores/auth'
import AccountCard from './AccountCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const form = reactive({ current: '', password: '', again: '' })
const error = ref('')
const busy = ref(false)

function clear() {
  Object.assign(form, { current: '', password: '', again: '' })
}

async function submit() {
  if (busy.value) return
  error.value = form.password === form.again ? '' : t('account.mismatch')
  if (error.value) return
  busy.value = true
  try {
    await unwrap(
      api.POST('/api/account/password', { body: { current: form.current, new: form.password } }),
    )
    clear()
    toast.success(t('account.passwordSaved'))
  } catch (e) {
    error.value = errorMessage(e, t('errors.generic'))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AccountCard :title="t('account.changePassword')" :description="t('account.passwordText')">
    <form
      class="grid gap-4 p-4 sm:grid-cols-2"
      novalidate
      data-testid="password-form"
      @submit.prevent="submit"
    >
      <!-- Tells a password manager whose password this is. -->
      <input type="hidden" autocomplete="username" :value="auth.user?.username" />
      <div class="grid gap-1.5 sm:col-span-2">
        <Label for="account-current">{{ t('account.current') }}</Label>
        <Input
          id="account-current"
          v-model="form.current"
          type="password"
          autocomplete="current-password"
        />
      </div>
      <div class="grid gap-1.5">
        <Label for="account-new">{{ t('account.new') }}</Label>
        <Input
          id="account-new"
          v-model="form.password"
          type="password"
          autocomplete="new-password"
        />
      </div>
      <div class="grid gap-1.5">
        <Label for="account-again">{{ t('account.again') }}</Label>
        <Input
          id="account-again"
          v-model="form.again"
          type="password"
          autocomplete="new-password"
        />
      </div>
      <div class="flex flex-wrap items-center justify-end gap-2 sm:col-span-2">
        <p v-if="error" class="mr-auto text-sm text-destructive" role="alert">{{ error }}</p>
        <Button
          type="submit"
          size="sm"
          :disabled="busy || !form.current || !form.password"
          data-testid="save-password"
        >
          <Spinner v-if="busy" /> {{ t('account.change') }}
        </Button>
      </div>
    </form>
  </AccountCard>
</template>
