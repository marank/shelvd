<script setup lang="ts">
// Title and cover sit on every level: the copy's wins over the release's, that one over the
// game's. Side by side it shows who has one and which applies; a click leads to the field.
import { Check, ChevronRight } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import type { FieldLevel } from '@/lib/itemFields'
import { cn } from '@/lib/utils'
import { useEditor } from '../composables/useEditor'

interface Step {
  level: FieldLevel
  title: string
  cover: string | null
}
const { t } = useI18n()
const editor = useEditor()
const steps = computed<Step[]>(() => {
  const work = editor.work.value!
  const release = editor.release.value
  const item = editor.item.value
  const list: Step[] = [
    {
      level: 'work',
      title: editor.workForm(work.id).title.trim(),
      cover: work.has_cover ? work.cover_url : null,
    },
  ]
  if (release)
    list.push({
      level: 'release',
      title: editor.releaseForm(release.id).title.trim(),
      cover: release.cover_from_game ? null : release.cover_url,
    })
  if (item)
    list.push({
      level: 'item',
      title: editor.itemForm(item.id).title.trim(),
      cover: item.has_cover_override ? item.cover_url : null,
    })
  return list
})
const applies = (of: 'title' | 'cover') => steps.value.filter((s) => s[of]).at(-1)?.level
const titleFrom = computed(() => applies('title'))
const coverFrom = computed(() => applies('cover'))
</script>

<template>
  <section class="rounded-xl border p-4" data-testid="value-chain">
    <h2 class="text-sm font-semibold">{{ t('editor.chain.title') }}</h2>
    <p class="text-xs text-muted-foreground">{{ t('editor.chain.hint') }}</p>
    <ol class="mt-3 flex flex-col gap-2 sm:flex-row sm:items-stretch">
      <li
        v-for="(step, i) in steps"
        :key="step.level"
        class="flex min-w-0 flex-1 items-center gap-2"
        :data-testid="`chain-${step.level}`"
      >
        <ChevronRight v-if="i" class="hidden size-4 shrink-0 text-muted-foreground sm:block" />
        <div
          class="flex min-w-0 flex-1 items-center gap-3 self-stretch rounded-lg bg-muted/40 p-2.5"
        >
          <button
            type="button"
            :class="
              cn(
                'relative grid size-14 shrink-0 place-items-center rounded-md text-xs text-muted-foreground hover:bg-muted',
                coverFrom === step.level && 'ring-2 ring-primary',
                !step.cover && 'border border-dashed',
              )
            "
            :aria-label="`${t(`levels.${step.level}`)}: ${t('fields.cover')}`"
            :data-applies="coverFrom === step.level || undefined"
            data-testid="chain-cover"
            @click="editor.goTo({ level: step.level, name: 'cover' })"
          >
            <CoverImage v-if="step.cover" :src="step.cover" title="" fit="box" class="size-13" />
            <span v-else>–</span>
          </button>
          <button
            type="button"
            class="min-w-0 flex-1 text-left"
            :data-applies="titleFrom === step.level || undefined"
            data-testid="chain-title"
            @click="editor.goTo({ level: step.level, name: 'title' })"
          >
            <span class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase">{{
              t(`levels.${step.level}`)
            }}</span>
            <span
              v-if="step.title"
              :class="
                cn(
                  'block text-sm break-words',
                  titleFrom === step.level ? 'font-medium' : 'text-muted-foreground',
                )
              "
              >{{ step.title }}</span
            >
            <span v-else class="block text-sm text-muted-foreground">{{
              t('editor.chain.none')
            }}</span>
            <span
              v-if="titleFrom === step.level"
              class="inline-flex items-center gap-1 text-xs text-primary"
            >
              <Check class="size-3" /> {{ t('editor.chain.applies') }}
            </span>
          </button>
        </div>
      </li>
    </ol>
  </section>
</template>
