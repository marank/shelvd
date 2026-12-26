<script setup lang="ts">
// Entering a game no source knows without leaving the round: its platform is all it takes.
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import NativeSelect from '@/components/app/NativeSelect.vue'
import PlatformIcon from '@/components/app/PlatformIcon.vue'
import { Button } from '@/components/ui/button'
import type { Platform } from '@/api/types'

const props = defineProps<{
  title: string
  /** The platform set for this round. */
  platform: Platform | null
  platforms: Platform[]
  frequent: Platform[]
}>()
const emit = defineEmits<{ add: [platform: Platform]; full: [] }>()
const { t } = useI18n()
const offered = computed(() => (props.platform ? [props.platform] : props.frequent))
const other = ref('')

function pickOther(id: string) {
  other.value = id
  const platform = props.platforms.find((p) => p.id === id)
  if (platform) emit('add', platform)
}
</script>

<template>
  <section class="grid gap-2 py-3" data-testid="own-game">
    <p class="text-sm break-words">{{ t('add.own.for', { title }) }}</p>
    <div class="flex flex-wrap gap-2">
      <Button
        v-for="p in offered"
        :key="p.id"
        type="button"
        variant="outline"
        class="pointer-coarse:h-11"
        data-testid="own-platform"
        @click="emit('add', p)"
      >
        <PlatformIcon :platform="p" fallback="symbol" class="size-5" />
        {{ p.short_name || p.name }}
      </Button>
      <NativeSelect
        v-if="!platform"
        :model-value="other"
        class="w-40"
        :aria-label="t('add.own.other')"
        data-testid="own-other"
        @update:model-value="pickOther"
      >
        <option value="" disabled>{{ t('add.own.other') }}</option>
        <option v-for="p in platforms" :key="p.id" :value="p.id">{{ p.name }}</option>
      </NativeSelect>
    </div>
    <Button
      type="button"
      variant="link"
      class="h-auto justify-self-start p-0 pointer-coarse:min-h-11"
      data-testid="own-full"
      @click="emit('full')"
    >
      {{ t('add.own.full') }}
    </Button>
  </section>
</template>
