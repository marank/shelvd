<script setup lang="ts">
// The signed-in person's own account: name, e-mail address, password.
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { api } from '@/api/client'
import { unwrap } from '@/api/errors'
import EditPage from '@/components/app/EditPage.vue'
import EditSection from '@/components/app/EditSection.vue'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { errorMessage } from '@/features/manage/composables/format'
import { useAuthStore } from '@/stores/auth'
import { keyboard } from '@/lib/keyboard'

const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()
const back = { name: 'home' }

const form = reactive({
  username: auth.user?.username ?? '',
  email: auth.user?.email ?? '',
  current: '',
  password: '',
  again: '',
})
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  if (form.password !== form.again) {
    error.value = t('account.mismatch')
    return
  }
  busy.value = true
  try {
    auth.user = await unwrap(
      api.PATCH('/api/account', { body: { username: form.username, email: form.email } }),
    )
    if (form.password)
      await unwrap(
        api.POST('/api/account/password', { body: { current: form.current, new: form.password } }),
      )
    await router.push(back)
  } catch (e) {
    error.value = errorMessage(e, t('errors.generic'))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <EditPage :title="t('account.title')" :back="back" :busy="busy" :error="error" @submit="submit">
    <EditSection :title="t('account.profile')">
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
    </EditSection>
    <EditSection :title="t('account.password')" :description="t('account.passwordText')">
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
    </EditSection>
  </EditPage>
</template>
