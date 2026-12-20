<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { RouteLocationRaw } from 'vue-router'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import type { FieldLevel } from '@/lib/itemFields'
import EditLevelHead, { type EditLevelStep } from './EditLevelHead.vue'

/**
 * Layout of every edit page: back link and title on top, sections in the middle, a
 * sticky bar with Cancel/Save at the bottom. The default slot goes inside the <form>.
 * A page that edits a game, a release or a copy names its `level`: the head then says
 * which of the three it is, how far a change reaches and leads to the other two.
 */
defineProps<{
  title: string
  description?: string
  back: RouteLocationRaw
  busy?: boolean
  saveLabel?: string
  error?: string
  level?: FieldLevel
  /** How far a change reaches: "Applies to all 4 releases, in every library." */
  reach?: string
  /** The levels one may edit from here (see EditLevelHead). */
  levels?: EditLevelStep[]
}>()
const emit = defineEmits<{ submit: [] }>()
const { t } = useI18n()
</script>

<template>
  <form class="flex min-h-0 flex-1 flex-col" novalidate @submit.prevent="emit('submit')">
    <header class="border-b px-4 py-3 md:px-6">
      <RouterLink
        :to="back"
        class="mb-1 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
        data-testid="edit-back"
      >
        <ArrowLeft class="size-3.5" /> {{ t('actions.back') }}
      </RouterLink>
      <EditLevelHead v-if="level" :level="level" :steps="levels" />
      <h1 class="text-lg font-semibold tracking-tight">{{ title }}</h1>
      <p v-if="description" class="text-sm text-muted-foreground">{{ description }}</p>
      <p v-if="reach" class="mt-1 max-w-3xl text-sm" data-testid="edit-reach">{{ reach }}</p>
    </header>
    <div class="flex-1 overflow-y-auto">
      <div class="mx-auto flex max-w-4xl flex-col divide-y px-4 md:px-6">
        <slot />
      </div>
    </div>
    <footer
      class="sticky bottom-0 flex items-center justify-end gap-2 border-t bg-background/90 px-4 py-2.5 backdrop-blur md:px-6"
    >
      <p
        v-if="error"
        class="mr-auto text-sm text-destructive"
        role="alert"
        data-testid="edit-error"
      >
        {{ error }}
      </p>
      <slot name="actions" />
      <Button as-child variant="ghost"
        ><RouterLink :to="back">{{ t('actions.cancel') }}</RouterLink></Button
      >
      <Button type="submit" :disabled="busy" data-testid="edit-save">
        <Spinner v-if="busy" />
        {{ saveLabel ?? t('actions.save') }}
      </Button>
    </footer>
  </form>
</template>
