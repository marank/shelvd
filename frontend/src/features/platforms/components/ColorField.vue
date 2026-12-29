<script setup lang="ts">
import { X } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { keyboard } from '@/lib/keyboard'

/** A colour, picked or typed; empty = what applies without one (`fallback`, `resetLabel`). */
defineProps<{ id: string; label: string; fallback: string; resetLabel: string }>()
const color = defineModel<string>({ required: true })
</script>

<template>
  <div class="grid gap-1.5 sm:col-span-2">
    <Label :for="id">{{ label }}</Label>
    <div class="flex flex-wrap items-center gap-2">
      <input
        :id="id"
        type="color"
        :value="color || fallback"
        class="h-9 w-12 cursor-pointer rounded-md border bg-transparent p-1"
        :data-testid="id"
        @input="color = ($event.target as HTMLInputElement).value"
      />
      <Input
        v-bind="keyboard.exact"
        v-model="color"
        class="tabular w-32 font-mono"
        placeholder="#e60012"
        :aria-label="label"
      />
      <Button
        v-if="color"
        type="button"
        variant="ghost"
        size="sm"
        :data-testid="`${id}-reset`"
        @click="color = ''"
      >
        <X class="size-4" /> {{ resetLabel }}
      </Button>
    </div>
  </div>
</template>
