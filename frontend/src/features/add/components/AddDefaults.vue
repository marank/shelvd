<script setup lang="ts">
// What every game added from now on gets: its platform and where the copy goes. The rarer
// details unfold.
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import NativeSelect from '@/components/app/NativeSelect.vue'
import { Button } from '@/components/ui/button'
import type { Platform } from '@/api/types'
import ChoiceNativeSelect from '@/features/items/components/ChoiceNativeSelect.vue'
import { useLocations } from '@/features/library/composables/useReference'
import type { AddDestination } from '@/stores/ui'
import type { ItemDetails } from '../composables/useItemDetails'
import DestinationSelect from './DestinationSelect.vue'
import ItemDetailsFields from './ItemDetailsFields.vue'
import PlatformChoice from './PlatformChoice.vue'

const props = defineProps<{
  libraryId: string
  platforms: Platform[]
  frequent: Platform[]
}>()
defineEmits<{ done: [] }>()
const platformId = defineModel<string>('platform', { required: true })
const details = defineModel<ItemDetails>('details', { required: true })
const destination = defineModel<AddDestination | ''>('destination', { required: true })
const { t } = useI18n()
const locations = useLocations(() => props.libraryId)
const all = ref(false)
</script>

<template>
  <form class="flex min-h-0 flex-col pt-2" data-testid="defaults" @submit.prevent="$emit('done')">
    <div class="grid min-h-0 grid-cols-1 gap-4 add-scroll overflow-y-auto px-4 sm:px-6">
      <p class="text-xs text-muted-foreground">{{ t('add.settings.text') }}</p>
      <PlatformChoice v-model="platformId" :platforms="platforms" :frequent="frequent" />
      <template v-if="all">
        <DestinationSelect v-model="destination" :library-id="libraryId" />
        <ItemDetailsFields
          v-if="destination !== 'track'"
          v-model:details="details"
          :library-id="libraryId"
        />
      </template>
      <div v-else-if="destination !== 'track'" class="grid grid-cols-2 gap-3">
        <div class="grid gap-1.5">
          <label for="defaults-location" class="text-sm font-medium">
            {{ t('fields.location') }}
          </label>
          <NativeSelect id="defaults-location" v-model="details.location_id">
            <option value="">{{ t('common.none') }}</option>
            <option v-for="l in locations.data.value ?? []" :key="l.id" :value="l.id">
              {{ l.path }}
            </option>
          </NativeSelect>
        </div>
        <div class="grid gap-1.5">
          <label for="defaults-format" class="text-sm font-medium">{{ t('fields.format') }}</label>
          <ChoiceNativeSelect id="defaults-format" v-model="details.format" field="format" />
        </div>
      </div>
      <p v-else class="text-sm text-muted-foreground">{{ t('add.settings.upcoming') }}</p>
      <Button
        v-if="!all"
        type="button"
        variant="link"
        class="h-auto justify-self-start p-0 pointer-coarse:min-h-11"
        data-testid="defaults-more"
        @click="all = true"
      >
        {{ t('add.settings.more') }}
      </Button>
    </div>
    <footer class="shrink-0 px-4 py-3 sm:px-6">
      <Button type="submit" class="w-full pointer-coarse:h-11">{{ t('add.settings.done') }}</Button>
    </footer>
  </form>
</template>
