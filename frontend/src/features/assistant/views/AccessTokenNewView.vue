<script setup lang="ts">
// A new access token: what it is for (its name) and which libraries it may read. Its
// secret is shown on the access page afterwards, once.
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import EditPage from '@/components/app/EditPage.vue'
import EditSection from '@/components/app/EditSection.vue'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useLibraries } from '@/features/library/composables/useLibraries'
import { errorMessage } from '@/features/manage/composables/format'
import { useAccessTokens } from '../composables/useAccessTokens'

const { t } = useI18n()
const router = useRouter()
const libraries = useLibraries()
const { create } = useAccessTokens()
const back = { name: 'assistant-access' }

const form = reactive({ name: '', libraries: [] as string[] })
const error = ref('')
const toggle = (id: string, on: boolean) =>
  (form.libraries = on ? [...form.libraries, id] : form.libraries.filter((l) => l !== id))

async function submit() {
  error.value = ''
  if (!form.name.trim()) {
    error.value = t('assistant.new.nameNeeded')
    return
  }
  try {
    await create.mutateAsync({ name: form.name, library_ids: form.libraries })
    await router.push(back)
  } catch (e) {
    error.value = errorMessage(e, t('errors.generic'))
  }
}
</script>

<template>
  <EditPage
    :title="t('assistant.new.title')"
    :back="back"
    :busy="create.isPending.value"
    :save-label="t('actions.create')"
    :error="error"
    @submit="submit"
  >
    <EditSection :title="t('assistant.new.name')" :description="t('assistant.new.nameText')">
      <div class="grid gap-1.5 sm:col-span-2">
        <Label for="token-name">{{ t('assistant.new.name') }}</Label>
        <Input
          id="token-name"
          v-model="form.name"
          maxlength="100"
          :placeholder="t('assistant.new.namePlaceholder')"
        />
      </div>
    </EditSection>
    <EditSection
      :title="t('assistant.new.libraries')"
      :description="t('assistant.new.librariesText')"
    >
      <div class="grid gap-2 sm:col-span-2">
        <label
          v-for="library in libraries.data.value ?? []"
          :key="library.id"
          class="flex items-center gap-2 text-sm"
        >
          <Checkbox
            :model-value="form.libraries.includes(library.id)"
            :data-testid="`token-library-${library.id}`"
            @update:model-value="(on) => toggle(library.id, on === true)"
          />
          {{ library.name }}
        </label>
      </div>
    </EditSection>
  </EditPage>
</template>
