<script setup lang="ts">
// The field of a picker: what is picked as chips, behind them the input that searches the
// list below. One line high like any other field, until the chips need more.
import { X } from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import { Badge } from '@/components/ui/badge'
import { keyboard } from '@/lib/keyboard'
import { cn } from '@/lib/utils'

const props = defineProps<{
  id: string
  names: string[]
  placeholder?: string
  listId: string
  activeId?: string
  /** No on-screen keyboard: the list is short enough to pick from. */
  quiet?: boolean
}>()
const query = defineModel<string>('query', { required: true })
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ remove: [index: number]; keydown: [event: KeyboardEvent] }>()
const { t } = useI18n()

function keydown(event: KeyboardEvent) {
  if (event.key === 'Backspace' && !query.value && props.names.length)
    emit('remove', props.names.length - 1)
  else emit('keydown', event)
}
</script>

<template>
  <div
    :class="
      cn(
        'flex min-h-9 w-full flex-wrap items-center gap-1 rounded-lg border border-input bg-transparent px-2 py-[3px] pointer-coarse:min-h-10 dark:bg-input/30',
        'focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/50',
      )
    "
    :data-testid="`${id}-picker`"
  >
    <Badge
      v-for="(name, i) in names"
      :key="name"
      variant="secondary"
      class="gap-1 pr-1"
      data-testid="picked"
    >
      {{ name }}
      <button
        type="button"
        class="rounded-sm text-muted-foreground hover:text-foreground"
        :aria-label="t('picker.remove', { name })"
        @click="emit('remove', i)"
      >
        <X class="size-3" />
      </button>
    </Badge>
    <input
      v-bind="keyboard.name"
      :id="id"
      v-model="query"
      role="combobox"
      autocomplete="off"
      :inputmode="quiet ? 'none' : undefined"
      :aria-expanded="open"
      :aria-controls="listId"
      :aria-activedescendant="open ? activeId : undefined"
      :placeholder="names.length ? '' : placeholder"
      :class="
        cn(
          'h-7 flex-1 bg-transparent text-base outline-none placeholder:text-muted-foreground md:text-sm',
          // Beside chips it only takes room of its own once something is typed.
          names.length && !query ? 'w-4 min-w-4' : 'min-w-24',
        )
      "
      @focus="open = true"
      @click="open = true"
      @input="open = true"
      @blur="open = false"
      @keydown="keydown"
    />
  </div>
</template>
