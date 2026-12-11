<script setup lang="ts">
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { Button, Input, Label, unwrap } from '@shelvd/addon-kit'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '../api'

const { t, d } = useI18n()
const client = useQueryClient()
const text = ref('')

const greetings = useQuery({
  queryKey: ['hello'],
  queryFn: () => unwrap(api.GET('/api/hello')),
})
const greet = useMutation({
  mutationFn: () => unwrap(api.POST('/api/hello', { body: { text: text.value } })),
  onSuccess: () => {
    text.value = ''
    return client.invalidateQueries({ queryKey: ['hello'] })
  },
})
</script>

<template>
  <header class="border-b px-4 py-3 md:px-6">
    <h1 class="text-lg font-semibold tracking-tight">{{ t('hello.title') }}</h1>
    <p class="text-sm text-muted-foreground">{{ t('hello.subtitle') }}</p>
  </header>

  <div class="grid max-w-xl gap-6 p-4 md:px-6">
    <form class="flex items-end gap-2" @submit.prevent="greet.mutate()">
      <div class="grid flex-1 gap-1.5">
        <Label for="hello-text">{{ t('hello.label') }}</Label>
        <Input id="hello-text" v-model="text" maxlength="200" data-testid="hello-text" />
      </div>
      <Button type="submit" :disabled="!text.trim() || greet.isPending.value">
        {{ t('hello.say') }}
      </Button>
    </form>

    <ul class="grid gap-2" data-testid="hello-list">
      <li
        v-for="greeting in greetings.data.value ?? []"
        :key="greeting.id"
        class="flex items-baseline justify-between gap-4 rounded-lg border bg-card px-4 py-2"
      >
        <span>{{ greeting.text }}</span>
        <span class="tabular font-mono text-xs text-emerald-600">
          {{ d(new Date(greeting.created_at), 'short') }}
        </span>
      </li>
    </ul>
  </div>
</template>
