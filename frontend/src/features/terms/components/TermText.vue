<script setup lang="ts">
import { BookOpen, Plus } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { RouteLocationRaw } from 'vue-router'
import MoreText from '@/components/app/MoreText.vue'
import { otherLanguage } from '@/lib/texts'
import { useAuthStore } from '@/stores/auth'

/** What a term or platform is about; without a text an admin's ways to one. */
const props = defineProps<{
  text: string
  language: string
  edit: RouteLocationRaw
  sources: { name: string; label: string; to: RouteLocationRaw }[]
  testid: string
}>()
const { t, locale } = useI18n()
const auth = useAuthStore()
/** The text is in another language than the reader's (theirs has none). */
const foreign = computed(() => otherLanguage(props.language, locale.value))
const LINK =
  'inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground pointer-coarse:py-2'
</script>

<template>
  <div v-if="text">
    <p
      v-if="foreign"
      class="mb-1 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
      :data-testid="`${testid}-description-language`"
    >
      {{ t('terms.onlyIn', { language: foreign }) }}
    </p>
    <MoreText :text="text" :data-testid="`${testid}-description`" />
  </div>
  <div v-else-if="auth.isAdmin" class="flex flex-wrap gap-x-4 gap-y-1">
    <RouterLink :to="edit" :class="LINK" :data-testid="`${testid}-add-description`">
      <Plus class="size-3.5" /> {{ t('terms.addDescription') }}
    </RouterLink>
    <RouterLink
      v-for="s in sources"
      :key="s.name"
      :to="s.to"
      :class="LINK"
      :data-testid="`${testid}-describe-empty-${s.name}`"
    >
      <BookOpen class="size-3.5" /> {{ t('terms.describe.menu', { source: s.label }) }}
    </RouterLink>
  </div>
</template>
