<script setup lang="ts">
// Changes an AI client outside of shelvd proposed: the page its link leads to.
import { ArrowLeft } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import ProposedChanges from '../components/ProposedChanges.vue'

defineProps<{ changeSetId: string }>()
const { t } = useI18n()
</script>

<template>
  <div class="flex min-w-0 flex-1 flex-col" data-testid="ChangesView">
    <header class="border-b px-4 py-3 md:px-6">
      <RouterLink
        :to="{ name: 'assistant-changes' }"
        class="mb-1 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
        data-testid="changes-all"
      >
        <ArrowLeft class="size-3.5" /> {{ t('assistant.changes.all') }}
      </RouterLink>
      <h1 class="text-lg font-semibold tracking-tight">{{ t('assistant.changes.title') }}</h1>
      <p class="text-sm text-muted-foreground">{{ t('assistant.changes.subtitle') }}</p>
    </header>
    <div class="max-w-4xl p-4 md:px-6">
      <ProposedChanges :id="changeSetId" :key="changeSetId" />
    </div>
  </div>
</template>
