<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { errorMessage } from '@/features/manage/composables/format'
import { keyboard } from '@/lib/keyboard'
import { useAuthStore } from '@/stores/auth'
import AccountCard from './AccountCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const form = reactive({
  username: auth.user?.username ?? '',
  email: auth.user?.email ?? '',
})
const changed = computed(
  () => form.username !== auth.user?.username || form.email !== auth.user.email,
)
const error = ref('')
const busy = ref(false)

async function submit() {
  if (!changed.value || busy.value) return
  error.value = ''
  busy.value = true
  try {
    auth.user = await unwrap(api.PATCH('/api/account', { body: { ...form } }))
    toast.success(t('account.saved'))
  } catch (e) {
    error.value = errorMessage(e, t('errors.generic'))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AccountCard :title="t('account.profile')">
    <form
      class="grid gap-4 p-4 sm:grid-cols-2"
      novalidate
      data-testid="profile-form"
      @submit.prevent="submit"
    >
      <div class="grid gap-1.5">
        <Label for="account-username">{{ t('account.username') }}</Label>
        <Input
          v-bind="keyboard.exact"
          id="account-username"
          v-model="form.username"
          maxlength="150"
          autocomplete="username"
        />
      </div>
      <div class="grid gap-1.5">
        <Label for="account-email">{{ t('account.email') }}</Label>
        <Input id="account-email" v-model="form.email" type="email" autocomplete="email" />
      </div>
      <div class="flex items-center justify-end gap-3 sm:col-span-2">
        <p v-if="error" class="mr-auto text-sm text-destructive" role="alert">{{ error }}</p>
        <Button type="submit" size="sm" :disabled="!changed || busy" data-testid="save-profile">
          <Spinner v-if="busy" /> {{ t('actions.save') }}
        </Button>
      </div>
    </form>
  </AccountCard>
</template>
