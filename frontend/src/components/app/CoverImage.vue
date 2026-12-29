<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef, watch } from 'vue'
import { framedAspect, frameLayout, type CoverFrame } from '@/lib/coverFrame'
import { brandColor } from '@/lib/labels'
import { cn } from '@/lib/utils'

/**
 * A cover, never cropped.
 * - fit "natural" (default): the box takes the cover's own aspect ratio (`aspect` =
 *   width / height from the API; unknown → the image's natural height).
 * - fit "box": a fixed square box with the cover fitted inside — for thumbnails in list
 *   rows, so rows stay the same height.
 * `frame` puts what the platform's boxes share around a cover that is the game's
 * (lib/coverFrame.ts): a strip beside the picture, or a corner on it.
 * Without a cover: initials on a tint of the platform's brand colour (5:7).
 */
const props = defineProps<{
  src?: string | null
  title: string
  manufacturer?: string
  aspect?: number | null
  frame?: CoverFrame | null
  fit?: 'natural' | 'box'
  /** "height": the class sets the height and the width follows the cover (hero images). */
  sizeBy?: 'width' | 'height'
  class?: string
}>()

const failed = ref(false)
/** Fades in once it is there; one the browser still has is there at once. */
const loaded = ref(false)
const image = useTemplateRef('image')
const look = () => (loaded.value = !!image.value?.complete)
onMounted(look)
watch(() => props.src, look, { flush: 'post' })
const showImage = computed(() => !!props.src && !failed.value)
const box = computed(() => props.fit === 'box')
const initials = computed(() =>
  props.title
    .split(/\s+/)
    .filter((w) => /^[\p{L}\p{N}]/u.test(w))
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase())
    .join(''),
)
const tint = computed(() => brandColor(props.manufacturer ?? ''))
/** The cover's own shape; unknown until the picture is there. */
const natural = ref<number>()
const own = computed(() => (showImage.value ? (props.aspect ?? natural.value) : 5 / 7))
function onLoad() {
  loaded.value = true
  const { naturalWidth, naturalHeight } = image.value ?? {}
  if (naturalWidth && naturalHeight) natural.value = naturalWidth / naturalHeight
}
const shape = computed(() =>
  props.frame ? framedAspect(own.value ?? 3 / 4, props.frame) : own.value,
)
const ratio = computed(() => (box.value ? '1 / 1' : shape.value && String(shape.value)))
/** A framed cover is as large as fits into a square box, else all of it. */
const inner = computed(() =>
  props.frame && box.value && shape.value
    ? { aspectRatio: String(shape.value), [shape.value < 1 ? 'height' : 'width']: '100%' }
    : undefined,
)
const layout = computed(() => props.frame && frameLayout(own.value ?? 3 / 4, props.frame))
</script>

<template>
  <div
    :class="
      cn(
        'relative overflow-hidden rounded-md',
        frame && box && 'flex',
        showImage ? (box ? 'bg-muted/50' : 'bg-transparent') : 'bg-muted',
        !showImage && 'ring-1 ring-foreground/5',
        props.class,
      )
    "
    :style="ratio ? { aspectRatio: ratio } : undefined"
    data-testid="cover"
  >
    <div
      class="relative flex flex-col overflow-hidden"
      :class="[frame && box ? 'm-auto' : ratio ? 'size-full' : sizeBy === 'height' && 'h-full']"
      :style="inner"
    >
      <div
        :class="['flex flex-col', frame ? 'absolute overflow-hidden' : 'min-h-0 flex-1']"
        :style="layout?.picture"
      >
        <img
          v-if="showImage"
          ref="image"
          :src="src ?? undefined"
          :alt="title"
          loading="lazy"
          decoding="async"
          class="transition-opacity duration-300"
          :class="[
            ratio
              ? 'relative min-h-0 w-full flex-1 object-contain'
              : sizeBy === 'height'
                ? 'block min-h-0 w-auto flex-1'
                : 'block h-auto w-full',
            !loaded && 'opacity-0',
          ]"
          @load="onLoad"
          @error="failed = true"
        />
        <div
          v-else
          data-testid="cover-placeholder"
          class="flex min-h-0 w-full flex-1 items-center justify-center font-mono text-2xl font-semibold tracking-tight text-foreground/50"
          :class="box && 'text-xs'"
          :style="{
            background: `linear-gradient(145deg, color-mix(in oklch, ${tint} 22%, transparent), color-mix(in oklch, ${tint} 6%, transparent))`,
          }"
        >
          {{ initials }}
        </div>
      </div>
      <!-- The fine line: a white strip still ends somewhere on a white page. -->
      <span
        v-if="frame"
        class="absolute inset-0"
        :style="{ boxShadow: 'inset 0 0 0 1px rgb(0 0 0 / 0.1)' }"
      >
        <img
          :src="frame.url"
          :alt="frame.name"
          class="absolute"
          :style="layout?.graphic"
          :data-frame="frame.position"
          data-testid="cover-frame"
        />
      </span>
    </div>
    <!-- Overlays (platform, status …) sit on the cover itself, whatever its shape. -->
    <slot />
  </div>
</template>
