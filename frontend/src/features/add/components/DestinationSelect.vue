<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import NativeSelect from '@/components/app/NativeSelect.vue'
import type { AddDestination } from '@/stores/ui'

/** Into the library or onto the wishlist; without a library there is only the latter. */
defineProps<{ libraryId: string }>()
const model = defineModel<AddDestination | ''>({ required: true })
const { t } = useI18n()
</script>

<template>
  <div class="grid gap-1.5">
    <label for="add-destination" class="text-sm font-medium">
      {{ t('add.settings.destination') }}
    </label>
    <NativeSelect id="add-destination" v-model="model" :disabled="!libraryId">
      <option value="">{{ t('add.settings.auto') }}</option>
      <option value="library">{{ t('add.settings.library') }}</option>
      <option value="track">{{ t('add.settings.track') }}</option>
    </NativeSelect>
  </div>
</template>
