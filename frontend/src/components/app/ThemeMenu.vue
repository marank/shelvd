<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import {
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
} from '@/components/ui/dropdown-menu'
import { LOCALES, setLocale, type Locale } from '@/i18n'
import { THEMES } from './themes'
import { useUiStore, type Theme } from '@/stores/ui'

const ui = useUiStore()
const { t, locale } = useI18n()
</script>

<template>
  <DropdownMenuLabel>{{ t('theme.label') }}</DropdownMenuLabel>
  <DropdownMenuRadioGroup
    :model-value="ui.theme"
    @update:model-value="(v) => ui.setTheme(v as Theme)"
  >
    <DropdownMenuRadioItem v-for="th in THEMES" :key="th.value" :value="th.value">
      <component :is="th.icon" class="size-4" />
      {{ t(`theme.${th.value}`) }}
    </DropdownMenuRadioItem>
  </DropdownMenuRadioGroup>
  <DropdownMenuLabel>{{ t('language.label') }}</DropdownMenuLabel>
  <DropdownMenuRadioGroup :model-value="locale" @update:model-value="(v) => setLocale(v as Locale)">
    <DropdownMenuRadioItem v-for="lang in LOCALES" :key="lang" :value="lang">
      {{ t(`language.${lang}`) }}
    </DropdownMenuRadioItem>
  </DropdownMenuRadioGroup>
</template>
