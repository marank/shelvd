<script setup lang="ts">
// The signed-in person's own account. Each card saves by itself, so nothing here waits for
// a button at the end of the page.
import { SlidersHorizontal, ShieldCheck, UserRound } from '@lucide/vue'
import { TabsList, TabsTrigger } from 'reka-ui'
import { computed, nextTick, useTemplateRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent } from '@/components/ui/tabs'
import TermMark from '@/features/terms/components/TermMark.vue'
import { slide } from '@/lib/slide'
import { useAuthStore } from '@/stores/auth'
import DisplayCard from '../components/DisplayCard.vue'
import PasswordCard from '../components/PasswordCard.vue'
import ProfileCard from '../components/ProfileCard.vue'

const { t } = useI18n()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const TABS = [
  { name: 'general', icon: UserRound },
  { name: 'settings', icon: SlidersHorizontal },
  { name: 'security', icon: ShieldCheck },
] as const
type Tab = (typeof TABS)[number]['name']
const CARDS = { general: ProfileCard, settings: DisplayCard, security: PasswordCard }
/** In the address, so a reload or a link opens the same one. */
const tab = computed<Tab>({
  get: () => TABS.find(({ name }) => name === route.query.tab)?.name ?? 'general',
  set: (name) => void router.replace({ query: { ...route.query, tab: name } }),
})

const root = useTemplateRef<HTMLElement>('root')
const find = (selector: string) => root.value?.querySelector<HTMLElement>(selector)
const place = (name: Tab) => TABS.findIndex((entry) => entry.name === name)
/** The mark glides to the open tab, whose content comes in from the side it is on. */
watch(tab, async (now, before) => {
  const old = find('[data-mark]')?.getBoundingClientRect()
  await nextTick()
  const mark = find('[data-mark]')
  const here = mark?.getBoundingClientRect()
  if (old && here?.width) {
    const move = `translateX(${old.x - here.x}px) scaleX(${old.width / here.width})`
    slide(mark, { transform: move }, 250)
  }
  const side = place(now) > place(before) ? '3rem' : '-3rem'
  slide(find(`[data-card=${now}]`), { transform: `translateX(${side})`, opacity: 0 }, 250)
})
</script>

<template>
  <!-- Hidden, not gone: what is typed in one tab is still there after a look at another. -->
  <Tabs
    v-model="tab"
    :unmount-on-hide="false"
    class="min-w-0 flex-1 flex-col gap-0"
    data-testid="AccountView"
  >
    <div ref="root">
      <header class="border-b">
        <div class="mx-auto max-w-3xl px-4 pt-6 md:px-6">
          <div class="flex items-center gap-4">
            <TermMark
              :name="auth.user?.username ?? ''"
              :image-url="null"
              class="size-16 shrink-0"
            />
            <div class="min-w-0 flex-1">
              <p class="font-mono text-[11px] tracking-wider text-muted-foreground uppercase">
                {{ t('account.title') }}
              </p>
              <div class="flex flex-wrap items-center gap-2">
                <h1 class="min-w-0 truncate text-2xl font-semibold tracking-tight">
                  {{ auth.user?.username }}
                </h1>
                <Badge v-if="auth.isAdmin" variant="secondary">{{
                  t('account.users.admin')
                }}</Badge>
              </div>
              <p v-if="auth.user?.email" class="truncate text-sm text-muted-foreground">
                {{ auth.user.email }}
              </p>
            </div>
          </div>
          <!-- They stand on the head's line; the mark slides along it to the open one. -->
          <TabsList class="-mx-2 mt-4 -mb-px flex justify-between sm:justify-start sm:gap-2">
            <TabsTrigger
              v-for="{ name, icon } in TABS"
              :key="name"
              :value="name"
              class="relative flex items-center gap-2 rounded-sm px-2 py-3 text-sm font-medium transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none"
              :class="tab === name ? 'text-foreground' : 'text-muted-foreground'"
              :data-testid="`tab-${name}`"
            >
              <component :is="icon" class="size-4" :class="tab === name && 'text-primary'" />
              {{ t(`account.tabs.${name}`) }}
              <span
                v-if="tab === name"
                class="absolute inset-x-0 bottom-0 h-0.5 origin-left bg-primary"
                data-mark
              />
            </TabsTrigger>
          </TabsList>
        </div>
      </header>
      <div class="mx-auto w-full max-w-3xl overflow-x-clip p-4 md:p-6">
        <TabsContent v-for="(card, name) in CARDS" :key="name" :value="name" :data-card="name">
          <component :is="card" />
        </TabsContent>
      </div>
    </div>
  </Tabs>
</template>
