<script setup lang="ts">
// What changes the view, on a phone: one button, and a drawer from below with all of it.
import { SlidersHorizontal } from '@lucide/vue'
import { provide, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { swipeAway } from '@/lib/swipeAway'
import { DRAWER } from './drawer'

/** `changed`: something in it isn't saved yet – a dot on the button says so. */
defineProps<{ changed?: string }>()
const { t } = useI18n()
const open = ref(false)
let after: (() => void) | undefined
function close(then?: () => void) {
  after = then
  open.value = false
}
provide(DRAWER, { close })
/** The focus goes back to the button, unless what follows needs it. */
function closed(event: Event) {
  if (!after) return
  event.preventDefault()
  after()
  after = undefined
}
const swipe = swipeAway(close, 'down')
</script>

<template>
  <Sheet v-model:open="open">
    <SheetTrigger as-child>
      <Button
        variant="outline"
        size="sm"
        class="relative order-1 h-8 gap-1 text-xs"
        :aria-label="changed && `${t('browse.customize')} (${changed})`"
        data-testid="customize"
      >
        <SlidersHorizontal class="size-4" /> {{ t('browse.customize') }}
        <span
          v-if="changed"
          class="absolute -top-1 -right-1 size-2.5 rounded-full bg-primary"
          data-testid="unsaved-dot"
        />
      </Button>
    </SheetTrigger>
    <SheetContent
      side="bottom"
      class="max-h-[85dvh] gap-0 rounded-t-2xl"
      :aria-describedby="undefined"
      data-testid="customize-drawer"
      @open-auto-focus.prevent
      @close-auto-focus="closed"
    >
      <!-- Pushed down by its head it goes; below that it may scroll. -->
      <SheetHeader class="relative touch-none px-4 pt-5 pb-2" v-on="swipe">
        <span
          class="absolute inset-x-0 top-2 mx-auto h-1 w-9 rounded-full bg-muted-foreground/40"
        />
        <SheetTitle>{{ t('browse.customize') }}</SheetTitle>
      </SheetHeader>
      <div
        class="flex min-h-0 flex-col gap-1 overflow-y-auto px-4 pb-[max(1rem,env(safe-area-inset-bottom))]"
      >
        <slot />
      </div>
    </SheetContent>
  </Sheet>
</template>
