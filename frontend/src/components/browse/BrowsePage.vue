<script setup lang="ts">
import { ChevronRight } from '@lucide/vue'
import { useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { errorMessage } from '@/lib/errors'

/**
 * The frame of every page one browses or manages things on: where it sits, its name and how many there are on the
 * left, what changes the view on the right, below it the entries (`BrowseCollection`), at the
 * bottom a line that sums them up. Head and content scroll together: on the phone only the
 * topbar stays put. Without a `status` there is no line at the bottom.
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
const scroller = useTemplateRef<HTMLElement>('scroller')
defineExpose({ scroller })
</script>

<template>
  <!-- Nothing sticks out while a column beside the page slides in and out. -->
  <div class="relative flex min-h-0 flex-1 overflow-hidden">
    <div class="flex min-w-0 flex-1 flex-col">
      <div ref="scroller" data-scroller class="flex-1 overflow-y-auto" data-testid="browse-scroll">
        <header
          class="flex flex-wrap items-end gap-x-4 gap-y-3 border-b px-4 pt-4 pb-3 md:px-6 md:pt-5 md:pb-4"
        >
          <div class="min-w-0 flex-1 basis-full sm:basis-auto">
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
          <div class="ml-auto flex items-center gap-1.5"><slot name="controls" /></div>
        </header>
        <div class="space-y-6 px-4 py-4 md:px-6">
          <Alert v-if="error" variant="destructive">
            <AlertDescription>{{ errorMessage(error, t('errors.generic')) }}</AlertDescription>
          </Alert>
          <slot v-else />
        </div>
      </div>

      <footer
        v-if="status !== undefined"
        class="tabular flex h-7 shrink-0 items-center gap-3 border-t bg-muted/40 px-4 font-mono text-[11px] text-muted-foreground md:px-6"
        data-testid="status-bar"
      >
        <span class="truncate">{{ status }}</span>
      </footer>
    </div>
    <slot name="aside" />
  </div>
</template>
