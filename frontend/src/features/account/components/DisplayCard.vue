<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import CoverImage from '@/components/app/CoverImage.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { LOCALES, setLocale, type Locale } from '@/i18n'
import { THEMES } from '@/components/app/themes'
import { useUiStore, type Theme } from '@/stores/ui'
import AccountCard from './AccountCard.vue'

/** How the app looks to this person; every choice applies at once. */
const { t, locale } = useI18n()
const ui = useUiStore()
const sample = { name: 'Switch', short_name: 'Switch', manufacturer: 'Nintendo' }
</script>

<template>
  <AccountCard :title="t('account.display')" :description="t('account.displayText')">
    <div class="divide-y">
      <div class="flex flex-wrap items-center justify-between gap-3 p-4">
        <div class="grid gap-1">
          <p id="account-theme" class="text-sm font-medium">{{ t('account.theme') }}</p>
          <p class="text-xs text-muted-foreground">{{ t('account.thisDevice') }}</p>
        </div>
        <ToggleGroup
          type="single"
          variant="outline"
          size="sm"
          aria-labelledby="account-theme"
          :model-value="ui.theme"
          @update:model-value="(v) => v && ui.setTheme(v as Theme)"
        >
          <ToggleGroupItem
            v-for="th in THEMES"
            :key="th.value"
            :value="th.value"
            :data-testid="`theme-${th.value}`"
          >
            <component :is="th.icon" class="size-4" /> {{ t(`theme.${th.value}`) }}
          </ToggleGroupItem>
        </ToggleGroup>
      </div>
      <div class="flex flex-wrap items-center justify-between gap-3 p-4">
        <div class="grid gap-1">
          <p id="account-language" class="text-sm font-medium">{{ t('language.label') }}</p>
          <p class="text-xs text-muted-foreground">{{ t('account.thisDevice') }}</p>
        </div>
        <ToggleGroup
          type="single"
          variant="outline"
          size="sm"
          aria-labelledby="account-language"
          :model-value="locale"
          @update:model-value="(v) => v && setLocale(v as Locale)"
        >
          <ToggleGroupItem v-for="lang in LOCALES" :key="lang" :value="lang">
            {{ t(`language.${lang}`) }}
          </ToggleGroupItem>
        </ToggleGroup>
      </div>
      <div class="flex items-center gap-4 p-4">
        <!-- What the switch does, on a cover of the grid. -->
        <div class="relative w-20 shrink-0" aria-hidden="true">
          <CoverImage :src="null" title="shelvd" manufacturer="Nintendo" class="w-full shadow-sm" />
          <span v-if="ui.coverBadges" class="pop absolute bottom-1.5 left-1.5">
            <PlatformBadge :platform="sample" />
          </span>
        </div>
        <div class="grid min-w-0 flex-1 gap-1">
          <Label for="account-badges">{{ t('account.coverBadges') }}</Label>
          <p class="text-xs text-muted-foreground">{{ t('account.coverBadgesText') }}</p>
        </div>
        <Switch id="account-badges" v-model="ui.coverBadges" data-testid="cover-badges" />
      </div>
    </div>
  </AccountCard>
</template>
