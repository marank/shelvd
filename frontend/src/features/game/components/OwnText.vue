<script setup lang="ts">
// What is said about the game, a release or a copy alone, in the reader's language if there.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { otherLanguage, textFor, type Texts } from '@/lib/texts'

const props = defineProps<{ texts: Texts | undefined }>()
const { t, locale } = useI18n()
const shown = computed(() => textFor(props.texts ?? {}, locale.value))
const language = computed(() => otherLanguage(shown.value.language, locale.value))
</script>

<template>
  <div v-if="shown.text" data-testid="own-text">
    <p
      v-if="language"
      class="mb-1 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
    >
      {{ t('terms.onlyIn', { language }) }}
    </p>
    <p class="text-sm leading-relaxed whitespace-pre-line" :lang="shown.language" dir="auto">
      {{ shown.text }}
    </p>
  </div>
</template>
