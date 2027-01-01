<script setup lang="ts">
import { EllipsisVertical } from '@lucide/vue'
import { computed } from 'vue'
import type { RouteLocationRaw } from 'vue-router'
import BackButton from '@/components/app/BackButton.vue'
import HeroStats from '@/components/app/HeroStats.vue'
import ToneBox from '@/components/app/ToneBox.vue'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { TermWork } from '../composables/useTermPages'
import CoverWall from './CoverWall.vue'

/** The top of a term's or platform's page, as wide as the page: its logo large and without a
 * box – else its name in its place –, a platform's device on the right, the figures, and
 * behind it all the covers of its games. */
defineProps<{
  title: string
  logo?: string | null
  logoTone?: string
  photo?: string | null
  photoTone?: string
  /** Lights the stage (a platform's colour); without one a cover does. */
  color?: string
  works: TermWork[]
  stats: InstanceType<typeof HeroStats>['$props']['extra']
  back: RouteLocationRaw
  menuLabel: string
  testid: string
}>()
const slots = defineSlots<{ kicker(): unknown; menu?(): unknown; default?(): unknown }>()
const hasMenu = computed(() => !!slots.menu)
</script>

<template>
  <section class="relative isolate overflow-hidden" :data-testid="`${testid}-hero`">
    <CoverWall :works="works" :color="color" :dimmed="!!photo" />
    <div class="mx-auto max-w-5xl px-4 py-4 md:px-6 md:py-6">
      <BackButton :fallback="back" />
      <div class="mt-4 flex flex-col gap-6 @3xl:min-h-72 @3xl:flex-row @3xl:items-center">
        <ToneBox
          v-if="photo"
          :tone="photoTone"
          photo
          class="grid h-52 grid-cols-1 grid-rows-1 place-items-center @3xl:order-last @3xl:h-72 @3xl:w-2/5 shrink-0"
          data-testid="term-photo"
        >
          <img :src="photo" :alt="title" class="max-h-full max-w-full object-contain arrive" />
        </ToneBox>
        <div
          class="min-w-0 flex-1 space-y-4"
          :class="!photo && works.length > 0 && '@3xl:max-w-2/3'"
        >
          <p
            class="flex flex-wrap items-center gap-1.5 font-mono text-[11px] tracking-wider text-muted-foreground uppercase"
            :data-testid="`${testid}-kicker`"
          >
            <slot name="kicker" />
          </p>
          <ToneBox
            v-if="logo"
            :tone="logoTone"
            class="block"
            :class="photo ? 'h-16 max-w-xs' : 'h-28 max-w-md @3xl:h-40'"
            data-testid="term-image"
          >
            <img :src="logo" alt="" class="size-full object-contain object-left" />
          </ToneBox>
          <div class="flex items-start gap-2">
            <h1
              class="min-w-0 leading-tight font-bold tracking-tight break-words"
              :class="
                logo || title.length > 24 ? 'text-2xl @3xl:text-3xl' : 'text-3xl @3xl:text-6xl'
              "
              :data-testid="`${testid}-title`"
            >
              {{ title }}
            </h1>
            <DropdownMenu v-if="hasMenu">
              <DropdownMenuTrigger as-child>
                <Button
                  variant="ghost"
                  size="icon-sm"
                  class="mt-0.5"
                  :aria-label="menuLabel"
                  :data-testid="`${testid}-menu`"
                >
                  <EllipsisVertical class="size-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" class="w-64"
                ><slot name="menu"
              /></DropdownMenuContent>
            </DropdownMenu>
          </div>
          <HeroStats large :extra="stats" />
          <slot />
        </div>
      </div>
    </div>
  </section>
</template>
