<script setup lang="ts">
// At a field that a level above has a value for: a chain while that one shows, a broken and
// paler one once this level replaces it.
import { Link2, Link2Off } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { FieldLevel } from '@/lib/itemFields'
import { useOrigin } from '../composables/useOrigin'

const props = defineProps<{ level: FieldLevel; name: string }>()
const { t } = useI18n()
const { inheritance } = useOrigin()
const link = computed(() => inheritance(props.level, props.name))
const words = computed(
  () =>
    link.value &&
    t(`editor.origin.${link.value.replaced ? 'replaces' : 'from'}.${link.value.from}`),
)
</script>

<template>
  <span
    v-if="link"
    class="shrink-0"
    :class="link.replaced ? 'text-muted-foreground opacity-50' : 'text-primary'"
    role="img"
    :title="words"
    :aria-label="words"
    :data-testid="`${link.replaced ? 'replaced' : 'inherited'}-${level}-${name}`"
  >
    <component :is="link.replaced ? Link2Off : Link2" class="size-4" />
  </span>
</template>
