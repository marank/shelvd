<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import { Spinner } from '@/components/ui/spinner'
import { canEdit, useLibrary } from '@/features/library/composables/useLibraries'
import DangerZoneCard from '../components/settings/DangerZoneCard.vue'
import GeneralCard from '../components/settings/GeneralCard.vue'
import ImportCard from '../components/settings/ImportCard.vue'
import MembersCard from '../components/settings/MembersCard.vue'
import PublicLinkCard from '../components/settings/PublicLinkCard.vue'

const { t } = useI18n()
const route = useRoute()
const libraryId = computed(() => String(route.params.libraryId ?? ''))
const library = useLibrary(libraryId)
const isOwner = computed(() => library.data.value?.role === 'owner')
</script>

<template>
  <BrowsePage
    :title="t('manage.settings.title')"
    :error="library.error.value"
    data-testid="LibrarySettingsView"
  >
    <template #path>{{ library.data.value?.name }}</template>
    <div v-if="library.isPending.value" class="flex justify-center py-10">
      <Spinner class="size-6" />
    </div>
    <div v-else-if="library.data.value" class="grid max-w-3xl gap-4">
      <GeneralCard :library="library.data.value" :is-owner="isOwner" />
      <MembersCard :library="library.data.value" :is-owner="isOwner" />
      <ImportCard v-if="canEdit(library.data.value.role)" :library="library.data.value" />
      <PublicLinkCard v-if="isOwner" :library="library.data.value" />
      <DangerZoneCard v-if="isOwner" :library="library.data.value" />
    </div>
  </BrowsePage>
</template>
