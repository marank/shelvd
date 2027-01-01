<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { Skeleton } from '@/components/ui/skeleton'

/** The frame of a term's or platform's page: the stage across the whole width, the rest in a
 * column below it; "not found", or a skeleton in the same shape while loading. */
defineProps<{ loaded: boolean; error: boolean }>()
const { t } = useI18n()
</script>

<template>
  <div data-scroller class="@container flex-1 overflow-y-auto">
    <p v-if="error" class="py-16 text-center text-muted-foreground">{{ t('errors.notFound') }}</p>
    <template v-else-if="loaded">
      <slot name="stage" />
      <div class="mx-auto max-w-5xl space-y-10 px-4 pb-8 md:px-6"><slot /></div>
    </template>
    <div v-else class="mx-auto max-w-5xl space-y-4 px-4 py-16 md:px-6" data-testid="page-pending">
      <Skeleton class="h-28 max-w-md @3xl:h-40" />
      <Skeleton class="h-8 w-1/3" />
      <Skeleton class="h-12 w-1/3" />
    </div>
  </div>
</template>
