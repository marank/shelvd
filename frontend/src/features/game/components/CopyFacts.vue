<script setup lang="ts">
// The copy you look at, as the page's one card (it's yours; the catalog details aren't
// boxed): its facts in three groups side by side – where it is, its state (format
// included), what it cost – each a list of icon and value (the field's name as a
// tooltip); its notes as a footer. Its actions sit in the section's heading; platform and
// region are the release's, whether it's lent is a figure in the page's head.
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Item } from '@/api/types'
import { useCopyFacts, type CopyFact } from '../composables/useCopyFacts'
import FactList from './FactList.vue'
import OwnText from './OwnText.vue'

const props = defineProps<{ item: Item }>()
const { t } = useI18n()
const factsOf = useCopyFacts()
const GROUPS: { key: string; fields: CopyFact[] }[] = [
  { key: 'place', fields: ['location.path', 'owner.name'] },
  {
    key: 'state',
    fields: [
      'copy.status',
      'copy.format',
      'copy.completeness',
      'copy.condition',
      'play.status',
      'copy.tags',
    ],
  },
  {
    key: 'purchase',
    fields: ['copy.acquired', 'copy.price', 'copy.value', 'copy.sold', 'copy.sold_price'],
  },
]
const groups = computed(() =>
  GROUPS.map(({ key, fields }) => ({ key, facts: factsOf(props.item, fields) })).filter(
    (group) => group.facts.length,
  ),
)
</script>

<template>
  <div class="overflow-hidden rounded-lg border bg-card" data-testid="copy-facts">
    <!-- As many equal columns as there are groups (viewers see no purchase). -->
    <div
      v-if="groups.length"
      class="grid grid-cols-1 divide-y @lg:divide-x @lg:divide-y-0"
      :class="groups.length === 3 ? '@lg:grid-cols-3' : groups.length === 2 && '@lg:grid-cols-2'"
      data-testid="copy-groups"
    >
      <div
        v-for="group in groups"
        :key="group.key"
        class="px-4 py-3"
        :data-testid="`copy-group-${group.key}`"
      >
        <p class="mb-2 font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
          {{ t(`items.page.groups.${group.key}`) }}
        </p>
        <FactList :facts="group.facts" class="grid" />
      </div>
    </div>

    <OwnText :texts="item.remarks" class="border-t px-4 py-3 first:border-t-0" />
    <p
      v-if="item.notes"
      class="border-t px-4 py-3 text-sm whitespace-pre-line text-muted-foreground"
      data-testid="copy-notes"
    >
      {{ item.notes }}
    </p>
  </div>
</template>
