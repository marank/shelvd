<script setup lang="ts">
// A card of an index: its tab looks out at the bottom of the dialog. Dragged up by the tab or
// tapped, the card comes along and the tab stays its head.
import { computed, nextTick, ref, useId, useTemplateRef, watch } from 'vue'

/** `blocked`: the other card is up. */
defineProps<{ name: string; title: string; side: 'left' | 'right'; blocked: boolean }>()
const open = defineModel<boolean>('open', { required: true })
const bodyId = useId()
const card = useTemplateRef('card')
const tab = useTemplateRef('tab')
const body = useTemplateRef('body')

/** How far the card is pushed down, in px, while a finger holds it. */
const pushed = ref<number | null>(null)
/** Pushed down that far, only the tab is left. */
const range = ref(1)
let from: { y: number; pushed: number } | null = null
let last = { y: 0, time: 0, speed: 0 }
let dragged = false

function grab(event: PointerEvent) {
  if (event.button || !card.value || !tab.value) return
  range.value = Math.max(1, card.value.offsetHeight - tab.value.offsetHeight)
  from = { y: event.clientY, pushed: open.value ? 0 : range.value }
  last = { y: event.clientY, time: event.timeStamp, speed: 0 }
  dragged = false
  tab.value.setPointerCapture(event.pointerId)
}

function drag(event: PointerEvent) {
  if (!from) return
  const way = event.clientY - from.y
  if (!dragged && Math.abs(way) < 6) return
  dragged = true
  const time = Math.max(1, event.timeStamp - last.time)
  last = { y: event.clientY, time: event.timeStamp, speed: (event.clientY - last.y) / time }
  pushed.value = Math.min(range.value, Math.max(0, from.pushed + way))
}

/** A flick decides by its direction, else the nearer end does. */
function release() {
  if (pushed.value !== null)
    open.value = Math.abs(last.speed) > 0.4 ? last.speed < 0 : pushed.value < range.value / 2
  pushed.value = null
  from = null
  // The click that may follow is no tap.
  setTimeout(() => (dragged = false))
}

function toggle() {
  if (!dragged) open.value = !open.value
}

const style = computed(() =>
  pushed.value === null
    ? undefined
    : { transform: `translateY(${pushed.value}px)`, transition: 'none' },
)
const shade = computed(() =>
  pushed.value === null
    ? undefined
    : { opacity: 1 - pushed.value / range.value, transition: 'none' },
)

// Off the field behind it: a phone's keyboard goes, and keys work on the card.
watch(open, async (now) => {
  if (!now) return
  await nextTick()
  body.value?.focus({ preventScroll: true })
})
</script>

<template>
  <div>
    <button
      type="button"
      tabindex="-1"
      aria-hidden="true"
      class="add-shade"
      :data-open="open"
      :style="shade"
      @click="open = false"
    />
    <section
      ref="card"
      class="add-card pointer-events-none absolute inset-x-0 bottom-0 flex max-h-[94%] flex-col"
      :data-open="open || pushed !== null"
      :data-up="open"
      :style="style"
      :aria-label="title"
      :inert="blocked"
      data-testid="add-drawer"
    >
      <button
        ref="tab"
        type="button"
        class="add-tab pointer-events-auto relative flex h-14 shrink-0 touch-none items-center gap-2.5 rounded-t-2xl border border-b-0 px-3.5 pt-2 text-left text-sm outline-none select-none focus-visible:ring-3 focus-visible:ring-ring/50"
        :class="side === 'left' ? 'ml-4' : 'mr-4 self-end'"
        :aria-expanded="open"
        :aria-controls="bodyId"
        :data-testid="`open-${name}`"
        @pointerdown="grab"
        @pointermove="drag"
        @pointerup="release"
        @pointercancel="release"
        @click="toggle"
      >
        <span
          class="absolute inset-x-0 top-1.5 mx-auto h-1 w-8 rounded-full bg-muted-foreground/40"
        />
        <slot name="tab" />
      </button>
      <div
        :id="bodyId"
        ref="body"
        tabindex="-1"
        class="pointer-events-auto flex min-h-0 flex-col rounded-t-2xl border-t bg-popover pb-(--under-keys) outline-none"
        :inert="!open"
      >
        <slot />
      </div>
    </section>
  </div>
</template>
