<script setup lang="ts">
// A series or company under the cover: always its name, and once the term is loaded its logo
// beside it, as high as label and name together. Linked to its page.
import ToneBox from '@/components/app/ToneBox.vue'
import { useCurrentLibrary } from '@/features/library/composables/useCurrentLibrary'
import { useTerm } from '@/features/terms/composables/useTermPages'
import { termPage, type TermKind } from '@/lib/terms'

const props = defineProps<{ kind: TermKind; id: string; name: string; label: string }>()
const { scope } = useCurrentLibrary()
const { data } = useTerm(
  () => props.kind,
  () => props.id,
  scope,
)
</script>

<template>
  <!-- At least 56 px high, so a logo has room; the text sits in the middle. -->
  <RouterLink
    :to="termPage(kind, id)"
    class="group flex min-h-14 items-stretch gap-3"
    data-testid="about-block"
  >
    <div class="flex min-w-0 flex-1 flex-col justify-center space-y-1">
      <p class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
        {{ label }}
      </p>
      <p class="text-sm font-semibold break-words group-hover:underline">{{ name }}</p>
    </div>
    <!-- The logo takes the block's height, whatever its shape (wide or square). -->
    <ToneBox
      v-if="data?.image_url"
      :tone="data.image_tone"
      class="relative w-2/5 shrink-0 rounded-md"
    >
      <img
        :src="data.image_url"
        alt=""
        class="absolute inset-0 size-full object-contain object-right p-1"
        data-testid="about-image"
      />
    </ToneBox>
  </RouterLink>
</template>
