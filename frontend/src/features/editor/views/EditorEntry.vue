<script setup lang="ts">
// The addresses of a release's and a copy's edit page: they lead into the editor of the game,
// which has to be looked up first.
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { Spinner } from '@/components/ui/spinner'
import { useItemById, useRelease } from '@/features/items/composables/useItem'
import { editorPage } from '@/lib/editor'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const id = (name: string) => computed(() => String(route.params[name] ?? ''))
const releaseId = id('releaseId')
const itemId = id('itemId')
const release = useRelease(releaseId)
const { item, isError } = useItemById(itemId)
const back = typeof route.query.back === 'string' ? route.query.back : undefined

watch(
  () =>
    release.data.value
      ? editorPage({ release: release.data.value }, back)
      : item.data.value && editorPage({ item: item.data.value }, back),
  (to) => to && void router.replace(to),
  { immediate: true },
)
</script>

<template>
  <p v-if="release.isError.value || isError" class="p-6 text-sm text-muted-foreground">
    {{ t('editor.gone') }}
  </p>
  <div v-else class="grid flex-1 place-items-center"><Spinner class="size-6" /></div>
</template>
