<script setup lang="ts">
import { useResizeObserver } from '@vueuse/core'
import { ref, useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import RichText from './RichText.vue'

/** A description cut to four lines; where there is more, a button shows all of it. */
defineProps<{ text: string }>()
const { t } = useI18n()
const expanded = ref(false)
const more = ref(false)
const shown = useTemplateRef('shown')
useResizeObserver(
  () => shown.value?.$el as HTMLElement | undefined,
  ([entry]) => {
    const element = entry?.target
    if (element && !expanded.value) more.value = element.scrollHeight > element.clientHeight + 1
  },
)
</script>

<template>
  <div>
    <RichText
      ref="shown"
      :text="text"
      class="text-sm leading-relaxed text-muted-foreground"
      :class="!expanded && 'line-clamp-4'"
    />
    <button
      v-if="more"
      type="button"
      class="mt-1 text-xs text-primary hover:underline pointer-coarse:py-2"
      :aria-expanded="expanded"
      data-testid="summary-more"
      @click="expanded = !expanded"
    >
      {{ expanded ? t('items.page.less') : t('items.page.more') }}
    </button>
  </div>
</template>
