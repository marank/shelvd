<script setup lang="ts">
// The two lines at a cover: whether there is one here, and whose is shown instead – or that
// the copy shows its own, where a tap leads.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { FieldLevel } from '@/lib/itemFields'
import { useEditor } from '../composables/useEditor'
import { useOrigin } from '../composables/useOrigin'

const props = defineProps<{ level: FieldLevel }>()
const { t } = useI18n()
const editor = useEditor()
const { below: findBelow, origin } = useOrigin()
const below = computed(() => findBelow(props.level))
const lines = computed(() => origin(props.level))
</script>

<template>
  <div class="text-xs text-muted-foreground">
    <p :data-testid="`cover-own-${level}`">{{ lines.own }}</p>
    <button
      v-if="below"
      type="button"
      class="relative block text-left text-primary hover:underline pointer-coarse:after:absolute pointer-coarse:after:inset-x-0 pointer-coarse:after:-inset-y-2"
      :data-testid="`cover-below-${level}`"
      @click="editor.goTo({ level: below, name: 'cover' })"
    >
      {{ t('editor.insteadCover') }}
    </button>
    <p v-else-if="lines.shown" :data-testid="`cover-from-${level}`">{{ lines.shown }}</p>
  </div>
</template>
