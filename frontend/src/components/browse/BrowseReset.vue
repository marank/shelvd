<script setup lang="ts">
import { RotateCcw } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { useDrawer } from './drawer'

/** Back to what a page starts with. */
const emit = defineEmits<{ reset: [] }>()
const { t } = useI18n()
const drawer = useDrawer()
</script>

<template>
  <Button
    variant="outline"
    :size="drawer ? 'default' : 'icon-sm'"
    :class="drawer && 'mt-2 w-full'"
    :aria-label="t('browse.reset')"
    :title="t('browse.reset')"
    data-testid="browse-reset"
    @click="emit('reset')"
  >
    <RotateCcw /> <template v-if="drawer">{{ t('browse.reset') }}</template>
  </Button>
</template>
