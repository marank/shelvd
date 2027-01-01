<script setup lang="ts">
import { ChevronRight } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { errorMessage } from '@/lib/errors'

/**
 * The frame of every page one browses or manages things on: where it sits, its name and how many there are on the
 * left, what changes the view on the right, below it the entries (`BrowseCollection`), at the
 * bottom a line that sums them up. A column beside the entries lies below the head, which
 * belongs to both. The head stays put while the entries scroll; on a phone, or
 * in a window as low as one held sideways, it scrolls away with them. Without a `status` there
 * is no line at the bottom.
 */
defineProps<{
  title: string
  count?: number
  status?: string
  /** What went wrong loading it: said instead of the content. */
  error?: Error | null
}>()
defineSlots<{
  /** What the page belongs to, before its name. */
  path?: () => unknown
  title?: () => unknown
  controls?: () => unknown
  default?: () => unknown
  /** A column beside it, and dialogs. */
  aside?: () => unknown
}>()
const { t, n } = useI18n()
const together = useMediaQuery('(max-width: 767.98px), (max-height: 499.98px)')
const whole = useTemplateRef<HTMLElement>('whole')
const content = useTemplateRef<HTMLElement>('content')
const scroller = computed(() => (together.value ? whole.value : content.value))
/** Only one of the two scrolls. */
const scrolls = (now: boolean) =>
  now ? { class: 'overflow-y-auto', 'data-scroller': '', 'data-testid': 'browse-scroll' } : {}
defineExpose({ scroller })
</script>

<template>
  <!-- Nothing sticks out while a column beside the page slides in and out. -->
  <!-- The head lies above both, the entries and the column beside them. -->
  <div
    class="relative grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)_auto] grid-rows-[auto_minmax(0,1fr)_auto] overflow-hidden"
  >
    <div
      ref="whole"
      :class="together ? 'col-start-1 row-span-2 row-start-1' : 'contents'"
      v-bind="scrolls(together)"
    >
      <header
        class="col-span-2 row-start-1 flex flex-wrap items-end gap-x-2 gap-y-3 border-b px-4 md:gap-x-4 pt-4 pb-3 md:px-6 md:pt-5 md:pb-4"
      >
        <!-- Leaves room for one button; what else there is goes below it. -->
        <div class="min-w-0 flex-1 basis-[calc(100%-9.5rem)] md:basis-auto">
          <nav
            :aria-label="t('browse.path')"
            class="flex min-w-0 items-center gap-1 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
          >
            <slot name="path" />
            <ChevronRight class="size-3 shrink-0" />
          </nav>
          <h1 class="flex min-w-0 items-baseline gap-2.5" data-testid="browse-title">
            <slot name="title">
              <span class="truncate text-xl font-semibold tracking-tight md:text-2xl">
                {{ title }}
              </span>
            </slot>
            <span
              v-if="count !== undefined"
              class="tabular shrink-0 font-mono text-[11px] text-muted-foreground"
              data-testid="browse-count"
            >
              {{ n(count) }}
            </span>
          </h1>
        </div>
        <div class="ml-auto flex items-center gap-1.5 max-md:contents">
          <slot name="controls" />
        </div>
      </header>
      <div ref="content" class="col-start-1 row-start-2" v-bind="scrolls(!together)">
        <div class="space-y-6 px-4 py-4 md:px-6">
          <Alert v-if="error" variant="destructive">
            <AlertDescription>{{ errorMessage(error, t('errors.generic')) }}</AlertDescription>
          </Alert>
          <slot v-else />
        </div>
      </div>
    </div>

    <footer
      v-if="status !== undefined"
      class="tabular col-start-1 row-start-3 flex h-7 items-center gap-3 border-t bg-muted/40 px-4 font-mono text-[11px] text-muted-foreground md:px-6"
      data-testid="status-bar"
    >
      <span class="truncate">{{ status }}</span>
    </footer>
    <div
      class="relative col-start-2 row-end-4 flex min-h-0"
      :class="together ? 'row-start-1' : 'row-start-2'"
    >
      <slot name="aside" />
    </div>
  </div>
</template>
