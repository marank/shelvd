<script setup lang="ts">
// An account as an admin keeps it: adding one, or its rights, lock and a new password.
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import EditPage from '@/components/app/EditPage.vue'
import EditSection from '@/components/app/EditSection.vue'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { errorMessage } from '@/features/manage/composables/format'
import { useAuthStore } from '@/stores/auth'
import { keyboard } from '@/lib/keyboard'
import { useUser } from '../composables/useUsers'

const props = defineProps<{ userId?: string }>()
const { t } = useI18n()
const router = useRouter()
const auth = useAuthStore()
const { user, create, update, password } = useUser(() => props.userId)
const back = { name: 'users' }
/** Nobody takes the admin right or the account from themselves. */
const own = computed(() => !!props.userId && props.userId === auth.user?.id)

const form = reactive({ username: '', email: '', password: '', admin: false, active: true })
watch(
  () => user.data.value,
  (found) => {
    if (found)
      Object.assign(form, {
        username: found.username,
        email: found.email,
        admin: found.is_staff,
        active: found.is_active,
      })
  },
  { immediate: true },
)
const error = ref('')
const busy = computed(
  () => create.isPending.value || update.isPending.value || password.isPending.value,
)

async function submit() {
  error.value = ''
  try {
    if (!props.userId) {
      await create.mutateAsync({
        username: form.username,
        email: form.email,
        password: form.password,
        is_staff: form.admin,
      })
    } else {
      await update.mutateAsync(
        own.value
          ? { email: form.email }
          : { email: form.email, is_staff: form.admin, is_active: form.active },
      )
      if (form.password) await password.mutateAsync(form.password)
    }
    await router.push(back)
  } catch (e) {
    error.value = errorMessage(e, t('errors.generic'))
  }
}
</script>

<template>
  <EditPage
    :title="userId ? form.username : t('account.users.add')"
    :back="back"
    :busy="busy"
    :save-label="userId ? undefined : t('actions.create')"
    :error="error"
    @submit="submit"
  >
    <EditSection :title="t('account.profile')">
      <div class="grid gap-1.5">
        <Label for="user-username">{{ t('account.username') }}</Label>
        <Input
          v-bind="keyboard.exact"
          id="user-username"
          v-model="form.username"
          maxlength="150"
          :disabled="!!userId"
          autocomplete="off"
        />
      </div>
      <div class="grid gap-1.5">
        <Label for="user-email">{{ t('account.email') }}</Label>
        <Input id="user-email" v-model="form.email" type="email" autocomplete="off" />
      </div>
    </EditSection>
    <EditSection
      :title="t('account.password')"
      :description="userId ? t('account.users.passwordText') : undefined"
    >
      <div class="grid gap-1.5 sm:col-span-2">
        <Label for="user-password">{{ userId ? t('account.new') : t('account.password') }}</Label>
        <Input
          id="user-password"
          v-model="form.password"
          type="password"
          autocomplete="new-password"
        />
      </div>
    </EditSection>
    <EditSection v-if="!own" :title="t('account.users.rights')">
      <div class="grid gap-3 sm:col-span-2">
        <label class="flex items-start gap-2 text-sm">
          <Checkbox
            :model-value="form.admin"
            class="mt-0.5"
            data-testid="user-admin"
            @update:model-value="(on) => (form.admin = on === true)"
          />
          <span class="grid gap-0.5">
            {{ t('account.users.admin') }}
            <span class="text-xs text-muted-foreground">{{ t('account.users.adminText') }}</span>
          </span>
        </label>
        <label v-if="userId" class="flex items-start gap-2 text-sm">
          <Checkbox
            :model-value="!form.active"
            class="mt-0.5"
            data-testid="user-locked"
            @update:model-value="(on) => (form.active = on !== true)"
          />
          <span class="grid gap-0.5">
            {{ t('account.users.locked') }}
            <span class="text-xs text-muted-foreground">{{ t('account.users.lockedText') }}</span>
          </span>
        </label>
      </div>
    </EditSection>
  </EditPage>
</template>
