<script setup lang="ts">
import { X } from '@lucide/vue'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'

/** All barcodes of a release; what is typed counts with Enter or on leaving the field. */
defineProps<{ id: string }>()
const model = defineModel<string[]>({ required: true })
const { t } = useI18n()
const typed = ref('')
function add() {
  const code = typed.value.replace(/\s+/g, '')
  typed.value = ''
  if (code && !model.value.includes(code)) model.value = [...model.value, code]
}
</script>

<template>
  <div class="space-y-2">
    <Input
      :id="id"
      v-model="typed"
      autocapitalize="characters"
      autocomplete="off"
      spellcheck="false"
      class="font-mono"
      :placeholder="t('items.addBarcode')"
      @keydown.enter.prevent="add"
      @blur="add"
    />
    <div v-if="model.length" class="flex flex-wrap gap-1.5">
      <Badge
        v-for="code in model"
        :key="code"
        variant="secondary"
        class="gap-1 pr-1 font-mono"
        data-testid="barcode"
      >
        {{ code }}
        <button
          type="button"
          class="rounded-sm text-muted-foreground hover:text-foreground"
          :aria-label="t('picker.remove', { name: code })"
          @click="model = model.filter((c) => c !== code)"
        >
          <X class="size-3" />
        </button>
      </Badge>
    </div>
  </div>
</template>
