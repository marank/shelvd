<script setup lang="ts">
// One collected game, changed before it is saved.
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import NativeSelect from '@/components/app/NativeSelect.vue'
import EditionInput from '@/features/works/components/EditionInput.vue'
import { TRACKING_STATUSES } from '@/features/watchlist/composables/useWatchlist'
import { REGIONS } from '../composables/useAddApi'
import { goesTo, type Draft } from '../composables/useAddRound'
import AddPanel from './AddPanel.vue'
import DestinationSelect from './DestinationSelect.vue'
import ItemDetailsFields from './ItemDetailsFields.vue'

const props = defineProps<{ draft: Draft; libraryId: string }>()
const emit = defineEmits<{ back: []; change: [draft: Draft] }>()
const { t } = useI18n()
const draft = ref<Draft>({ ...props.draft, details: { ...props.draft.details } })
</script>

<template>
  <AddPanel
    :title="draft.title"
    :text="draft.platform.name"
    :submit-label="t('add.settings.apply')"
    data-testid="draft-form"
    @back="emit('back')"
    @submit="emit('change', draft)"
  >
    <!-- A release of the catalog is what it is. -->
    <div v-if="draft.source.kind !== 'release'" class="grid gap-3 sm:grid-cols-2">
      <div class="grid gap-1.5">
        <label for="draft-region" class="text-sm font-medium">{{ t('fields.region') }}</label>
        <NativeSelect id="draft-region" v-model="draft.region">
          <option v-for="r in REGIONS" :key="r" :value="r">{{ t(`choices.region.${r}`) }}</option>
        </NativeSelect>
      </div>
      <div v-if="draft.source.kind === 'own'" class="grid gap-1.5">
        <label for="draft-edition" class="text-sm font-medium">{{ t('fields.edition') }}</label>
        <EditionInput
          id="draft-edition"
          v-model="draft.edition"
          :placeholder="t('add.manual.editionHint')"
        />
      </div>
    </div>
    <DestinationSelect v-model="draft.destination" :library-id="libraryId" />
    <div v-if="goesTo(draft) === 'track'" class="grid gap-1.5">
      <label for="track-status" class="text-sm font-medium">{{ t('fields.status') }}</label>
      <NativeSelect id="track-status" v-model="draft.status">
        <option v-for="s in TRACKING_STATUSES" :key="s" :value="s">
          {{ t(`choices.tracking.${s}`) }}
        </option>
      </NativeSelect>
    </div>
    <ItemDetailsFields v-else v-model:details="draft.details" :library-id="libraryId" per-copy />
  </AddPanel>
</template>
