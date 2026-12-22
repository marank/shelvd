<script setup lang="ts">
// A saved view a model proposed: what it filters, how it sorts and groups, and how much it
// shows right now. Once added it leads there.
import { ArrowRight, Bookmark } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Checkbox } from '@/components/ui/checkbox'
import type { ChangeSet } from '@/api/types'
import { fieldChoice, useChoiceLabel, useFieldLabel } from '@/lib/itemFields'

type View = NonNullable<ChangeSet['view']>
const props = defineProps<{ view: View; libraryId: string; pickable: boolean }>()
const on = defineModel<boolean>({ required: true })
const { t } = useI18n()
const label = useFieldLabel()
const choice = useChoiceLabel()
/** A filter's values as the person reads them: a status or region by its name here. */
function named(field: string, values: string[]): string {
  const kind = fieldChoice(field)
  return values.map((value) => (kind ? choice(kind, value) : value)).join(', ')
}
const sorted = computed(() =>
  props.view.sort
    .map((key) =>
      key.startsWith('-')
        ? t('assistant.changes.view.descending', { field: label(key.slice(1)) })
        : label(key),
    )
    .join(', '),
)
const grouped = computed(() => props.view.group_by.map(label).join(' › '))
const LABEL = 'font-mono text-[11px] tracking-wider text-muted-foreground uppercase'
</script>

<template>
  <article
    class="flex min-w-0 gap-3 rounded-lg border bg-card p-3"
    :class="on ? '' : 'opacity-50'"
    data-testid="proposed-view"
  >
    <label v-if="pickable" class="mt-0.5">
      <span class="sr-only">{{ view.name }}</span>
      <Checkbox
        :model-value="on"
        data-testid="view-pick"
        @update:model-value="(picked) => (on = picked === true)"
      />
    </label>
    <Bookmark class="mt-0.5 size-4 shrink-0 text-muted-foreground" />
    <div class="grid min-w-0 flex-1 gap-3">
      <div class="grid min-w-0 gap-0.5">
        <p :class="LABEL">{{ t('assistant.changes.view.new') }}</p>
        <p class="text-sm font-medium break-words">{{ view.name }}</p>
        <p
          v-if="view.count !== null"
          class="text-xs text-muted-foreground"
          data-testid="view-count"
        >
          {{ t('assistant.changes.view.count', { n: view.count }, view.count) }}
        </p>
      </div>
      <dl class="grid gap-2 text-sm">
        <div
          v-if="view.filters.length"
          class="grid min-w-0 items-baseline gap-x-3 gap-y-0.5 @md:grid-cols-[8.5rem_1fr]"
        >
          <dt :class="LABEL">
            {{ t(`assistant.changes.view.match.${view.match}`) }}
          </dt>
          <dd class="grid min-w-0 gap-1">
            <p
              v-for="(filter, index) in view.filters"
              :key="index"
              class="break-words"
              data-testid="view-filter"
            >
              {{ label(filter.field) }}
              <span class="text-muted-foreground">{{
                t(`assistant.changes.view.ops.${filter.op}`)
              }}</span>
              {{ named(filter.field, filter.values) }}
            </p>
          </dd>
        </div>
        <div class="grid min-w-0 items-baseline gap-x-3 gap-y-0.5 @md:grid-cols-[8.5rem_1fr]">
          <dt :class="LABEL">{{ t('assistant.changes.view.sort') }}</dt>
          <dd class="min-w-0 break-words">{{ sorted }}</dd>
        </div>
        <div
          v-if="grouped"
          class="grid min-w-0 items-baseline gap-x-3 gap-y-0.5 @md:grid-cols-[8.5rem_1fr]"
        >
          <dt :class="LABEL">{{ t('assistant.changes.view.group') }}</dt>
          <dd class="min-w-0 break-words">{{ grouped }}</dd>
        </div>
      </dl>
      <RouterLink
        v-if="view.overview_id"
        :to="{ name: 'explorer', params: { libraryId }, query: { v: view.overview_id } }"
        class="inline-flex w-fit items-center gap-1 text-sm font-medium text-primary hover:underline"
        data-testid="view-open"
      >
        {{ t('assistant.changes.view.open') }} <ArrowRight class="size-4" />
      </RouterLink>
    </div>
  </article>
</template>
