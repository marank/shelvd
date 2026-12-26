<script setup lang="ts">
// The games collected so far, newest first. None is saved yet: change one or take it out.
import { Check, X } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import type { Owned } from '@/features/library/composables/useOwned'
import { useLocations } from '@/features/library/composables/useReference'
import { goesTo, isOwned, type Draft } from '../composables/useAddRound'

const props = defineProps<{
  drafts: Draft[]
  libraryId: string
  owned?: Owned
  /** Saving is under way, this one right now. */
  savingId: string
}>()
defineEmits<{ edit: [draft: Draft]; remove: [id: string] }>()
const { t } = useI18n()
const locations = useLocations(() => props.libraryId)

function line(draft: Draft): string {
  const upcoming = goesTo(draft) === 'track'
  const place = locations.data.value?.find((l) => l.id === draft.details.location_id)?.name
  return [
    draft.platform.short_name || draft.platform.name,
    draft.edition,
    ...(upcoming
      ? [t('add.settings.track')]
      : [place, draft.details.format === 'digital' && t('choices.format.digital')]),
    draft.recognised ? t('add.list.recognised') : draft.code && t('add.list.barcode'),
  ]
    .filter(Boolean)
    .join(' · ')
}
</script>

<template>
  <ul class="divide-y" data-testid="drafts">
    <li
      v-for="draft in drafts"
      :key="draft.id"
      class="flex items-center gap-3 py-2"
      data-testid="draft"
    >
      <CoverImage
        fit="box"
        :src="draft.cover"
        :title="draft.title"
        :manufacturer="draft.platform.manufacturer"
        class="w-10 shrink-0"
      />
      <div class="min-w-0 flex-1">
        <p class="text-sm font-medium break-words">{{ draft.title }}</p>
        <p class="text-xs text-muted-foreground">{{ line(draft) }}</p>
        <p
          v-if="isOwned(draft, owned)"
          class="flex items-center gap-1 text-xs text-success"
          data-testid="draft-owned"
        >
          <Check class="size-3.5 shrink-0" />{{ t('add.list.owned') }}
        </p>
        <p v-if="draft.error" class="text-xs text-destructive" role="alert">{{ draft.error }}</p>
      </div>
      <Spinner v-if="savingId === draft.id" class="mr-3 text-muted-foreground" />
      <template v-else-if="!savingId">
        <Button
          type="button"
          variant="ghost"
          size="sm"
          class="text-primary"
          data-testid="draft-edit"
          @click="$emit('edit', draft)"
        >
          {{ t('add.list.edit') }}
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          :aria-label="t('add.list.remove', { title: draft.title })"
          data-testid="draft-remove"
          @click="$emit('remove', draft.id)"
        >
          <X class="size-4 text-muted-foreground" />
        </Button>
      </template>
    </li>
  </ul>
</template>
