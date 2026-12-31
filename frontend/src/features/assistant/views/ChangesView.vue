<script setup lang="ts">
// Changes an AI client outside of shelvd proposed: the page its link leads to.
import { useI18n } from 'vue-i18n'
import BrowsePage from '@/components/browse/BrowsePage.vue'
import ProposedChanges from '../components/ProposedChanges.vue'

defineProps<{ changeSetId: string }>()
const { t } = useI18n()
</script>

<template>
  <BrowsePage :title="t('assistant.changes.title')" data-testid="ChangesView">
    <template #path>
      <RouterLink
        :to="{ name: 'assistant-changes' }"
        class="hover:text-foreground"
        data-testid="changes-all"
      >
        {{ t('assistant.changes.all') }}
      </RouterLink>
    </template>
    <div class="grid max-w-4xl gap-4">
      <p class="text-sm text-muted-foreground">{{ t('assistant.changes.subtitle') }}</p>
      <ProposedChanges :id="changeSetId" :key="changeSetId" />
    </div>
  </BrowsePage>
</template>
