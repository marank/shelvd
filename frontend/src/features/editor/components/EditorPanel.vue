<script setup lang="ts">
// The chosen level: which entry it is, how far a change reaches, its groups of fields and – where
// there is no column for it – what else can be done with it. The head is as high on every level, so nothing moves in between.
import { Library, Lock, Users } from '@lucide/vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Platform } from '@/api/types'
import PlatformIcon from '@/components/app/PlatformIcon.vue'
import { LEVELS, type FieldLevel } from '@/lib/itemFields'

const props = defineProps<{
  level: FieldLevel
  title: string
  detail: string
  reach: string
  locked?: boolean
  /** Its logo stands for a release or copy, which then is the small sign on its corner. */
  platform?: Platform
}>()
const { t } = useI18n()
const meta = computed(() => LEVELS.find((l) => l.key === props.level)!)
const own = computed(() => meta.value.scope === 'library')
</script>

<template>
  <section class="@container" :data-testid="`editor-${level}`">
    <header class="mb-6 flex flex-wrap items-center gap-x-4 gap-y-3">
      <div class="flex min-w-0 flex-1 basis-60 items-center gap-3.5">
        <span
          class="relative grid size-14 shrink-0 place-items-center rounded-xl bg-primary/10 text-primary"
          aria-hidden="true"
        >
          <template v-if="platform?.icon_url">
            <PlatformIcon :platform="platform" class="size-9" />
            <span
              class="absolute -right-1 -bottom-1 rounded-full border bg-background p-1"
              data-testid="level-sign"
            >
              <component :is="meta.icon" class="size-3.5" />
            </span>
          </template>
          <component :is="meta.icon" v-else class="size-7" />
        </span>
        <div class="min-w-0 flex-1">
          <p class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
            {{ t(`levels.${level}`) }}
          </p>
          <h2 class="truncate text-lg leading-6 font-bold tracking-tight" :title="title">
            {{ title }}
          </h2>
          <p class="h-4 truncate text-xs text-muted-foreground" :title="detail">{{ detail }}</p>
        </div>
        <div v-if="$slots.actions" class="ml-auto shrink-0"><slot name="actions" /></div>
      </div>
      <p
        class="inline-flex max-w-full items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs"
        :class="own ? 'border-primary/30 text-primary' : 'text-muted-foreground'"
        :data-testid="`reach-${level}`"
      >
        <component :is="locked ? Lock : own ? Library : Users" class="size-3.5 shrink-0" />
        <span class="truncate">{{ locked ? t('editor.locked') : reach }}</span>
      </p>
    </header>
    <div class="space-y-3">
      <slot />
    </div>
  </section>
</template>
