<script setup lang="ts" generic="K extends string">
import { ChevronsDownUp, ChevronsUpDown, Rows3 } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useDrawer } from './drawer'
import type { SectionKey } from './source'

/** The field whose groups head sections of the list ('' = none), out of `fields`: clusters
 * with a line between them. With `allCollapsed` set, the menu also folds all sections in or
 * out. */
defineProps<{
  modelValue: SectionKey<K>
  fields: readonly (readonly K[])[]
  label: (key: K) => string
  allCollapsed?: boolean | null
}>()
const emit = defineEmits<{ 'update:modelValue': [value: SectionKey<K>]; toggleAll: [] }>()
const { t } = useI18n()
/** There its name stands beside it already. */
const drawer = useDrawer()

const NONE = '-'
</script>

<template>
  <DropdownMenu>
    <DropdownMenuTrigger as-child>
      <Button
        variant="outline"
        size="sm"
        class="h-8 max-w-56 gap-1 text-xs"
        data-testid="section-picker"
        :aria-label="t('browse.sections')"
        :title="t('browse.sections')"
      >
        <Rows3 class="size-4" />
        <span class="truncate">
          {{
            modelValue ? label(modelValue) : t(drawer ? 'browse.sectionsNone' : 'browse.sections')
          }}
        </span>
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="start" class="max-h-80 w-56 overflow-y-auto">
      <template v-if="allCollapsed !== undefined && allCollapsed !== null">
        <DropdownMenuItem data-testid="toggle-all-sections" @select="emit('toggleAll')">
          <ChevronsUpDown v-if="allCollapsed" class="size-4" />
          <ChevronsDownUp v-else class="size-4" />
          {{ allCollapsed ? t('browse.expandAll') : t('browse.collapseAll') }}
        </DropdownMenuItem>
        <DropdownMenuSeparator />
      </template>
      <DropdownMenuRadioGroup
        :model-value="modelValue || NONE"
        @update:model-value="(v) => emit('update:modelValue', v === NONE ? '' : (v as K))"
      >
        <DropdownMenuRadioItem :value="NONE" data-testid="section-none">
          {{ t('browse.sectionsNone') }}
        </DropdownMenuRadioItem>
        <template v-for="(cluster, index) in fields" :key="index">
          <DropdownMenuSeparator />
          <DropdownMenuRadioItem
            v-for="field in cluster"
            :key="field"
            :value="field"
            :data-testid="`section-${field}`"
          >
            {{ label(field) }}
          </DropdownMenuRadioItem>
        </template>
      </DropdownMenuRadioGroup>
    </DropdownMenuContent>
  </DropdownMenu>
</template>
