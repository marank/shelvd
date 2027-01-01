<script setup lang="ts">
import {
  ArrowUpRight,
  EllipsisVertical,
  HandCoins,
  Image as ImageIcon,
  Pencil,
  RotateCcw,
  Trash2,
} from '@lucide/vue'
import { defineAsyncComponent, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import CoverImage from '@/components/app/CoverImage.vue'
import HeroStats from '@/components/app/HeroStats.vue'
import PlatformBadge from '@/components/app/PlatformBadge.vue'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import type { Item } from '@/api/types'
import AddToListMenu from '@/features/lists/components/AddToListMenu.vue'
import ActiveLoan from '@/features/items/components/ActiveLoan.vue'
import { useItemMutations } from '@/features/items/composables/useItem'
import { useAddonFigures } from '@/addons'
import { coverFrame } from '@/lib/coverFrame'
import { editorPage } from '@/lib/editor'
import { COLUMN_HEAD } from './columnHead'

const TakeCoverDialog = defineAsyncComponent(
  () => import('@/features/integrations/components/TakeCoverDialog.vue'),
)

/** The top of the explorer's column: the cover in its own light, beside it what it is and –
 * the slot – what the person says of it; below the loan while it's lent and a few figures. */
const props = defineProps<{ item: Item; libraryId: string; editable: boolean }>()
const emit = defineEmits<{ remove: [] }>()
const { t } = useI18n()
const { giveBack } = useItemMutations(() => props.libraryId)
// Add-ons' figures (e.g. play time) belong to the game and platform, not the copy.
const addonFigures = useAddonFigures(() => ({
  workId: props.item.release.work_id,
  platformId: props.item.release.platform.id,
}))

const findingCover = ref(false)
async function returnLoan(loanId: string) {
  await giveBack.mutateAsync(loanId)
  toast.success(t('items.returned'))
}
</script>

<template>
  <header class="relative isolate space-y-5" data-testid="item-hero">
    <div
      v-if="item.cover_url"
      class="pointer-events-none absolute -inset-x-4 -top-4 -z-10 h-80 overflow-hidden mask-[linear-gradient(black,transparent)] opacity-50"
      aria-hidden="true"
    >
      <img
        :src="item.cover_url"
        alt=""
        class="size-full scale-125 object-cover blur-3xl saturate-150"
      />
    </div>
    <div :class="COLUMN_HEAD">
      <CoverImage
        :src="item.cover_url"
        :aspect="item.cover_aspect"
        :frame="coverFrame(item.release)"
        :title="item.title"
        :manufacturer="item.release.platform.manufacturer"
        class="w-full self-start shadow-lg @sm:row-span-2"
      />
      <div class="min-w-0 space-y-2">
        <div class="flex items-start gap-1">
          <h1
            class="min-w-0 flex-1 text-xl leading-tight font-bold tracking-tight break-words @xl:text-2xl"
          >
            <RouterLink
              :to="{ name: 'item', params: { itemId: item.id } }"
              class="hover:underline"
              data-testid="item-title"
              >{{ item.title }}</RouterLink
            >
            <span
              v-if="item.release.release_number"
              class="ml-1 font-normal text-muted-foreground"
              data-testid="item-suffix"
              >#{{ item.release.release_number }}</span
            >
          </h1>
          <DropdownMenu>
            <DropdownMenuTrigger as-child>
              <Button
                variant="ghost"
                size="icon-sm"
                class="-mt-1 -mr-2"
                :aria-label="t('works.copyActions')"
                data-testid="item-menu"
              >
                <EllipsisVertical class="size-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="w-64">
              <DropdownMenuItem as-child>
                <RouterLink
                  data-testid="open-item"
                  :to="{ name: 'item', params: { itemId: item.id } }"
                >
                  <ArrowUpRight class="size-4" /> {{ t('explorer.openCopy') }}
                </RouterLink>
              </DropdownMenuItem>
              <template v-if="editable">
                <DropdownMenuItem as-child>
                  <RouterLink data-testid="edit-copy" :to="editorPage({ item }, $route.fullPath)">
                    <Pencil class="size-4" /> {{ t('actions.edit') }}
                  </RouterLink>
                </DropdownMenuItem>
                <DropdownMenuItem v-if="!item.active_loan" as-child>
                  <RouterLink
                    data-testid="lend-copy"
                    :to="{ name: 'item-lend', params: { itemId: item.id } }"
                  >
                    <HandCoins class="size-4" /> {{ t('items.lend') }}
                  </RouterLink>
                </DropdownMenuItem>
                <DropdownMenuItem
                  v-else
                  data-testid="return-copy"
                  @select="returnLoan(item.active_loan.id)"
                >
                  <RotateCcw class="size-4" /> {{ t('items.giveBack') }}
                </DropdownMenuItem>
                <DropdownMenuItem data-testid="find-cover" @select="findingCover = true">
                  <ImageIcon class="size-4" /> {{ t('integrations.covers.search') }}
                </DropdownMenuItem>
              </template>
              <AddToListMenu sub :release-id="item.release.id" :item-id="item.id" />
              <template v-if="editable">
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  variant="destructive"
                  data-testid="delete-copy"
                  @select="emit('remove')"
                >
                  <Trash2 class="size-4" /> {{ t('works.deleteCopy') }}
                </DropdownMenuItem>
              </template>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
        <div class="flex flex-wrap items-center gap-1.5">
          <PlatformBadge :platform="item.release.platform" />
          <Badge variant="outline" class="font-mono text-[11px] uppercase">
            {{ item.release.region }}
          </Badge>
          <Badge v-if="item.release.edition" variant="secondary">
            {{ item.release.edition }}
          </Badge>
          <Badge
            v-if="item.overrides.length"
            variant="outline"
            :title="
              t('items.overrides.current', {
                fields: item.overrides.map((f) => t(`items.overrides.fields.${f}`)).join(', '),
              })
            "
            data-testid="own-values"
          >
            {{ t('items.overrides.badge') }}
          </Badge>
          <!-- Owned is the normal case: only say when it's sold. -->
          <Badge v-if="item.status !== 'owned'" variant="outline" data-testid="item-status">
            {{ t(`choices.status.${item.status}`) }}
          </Badge>
        </div>
      </div>
      <div class="col-span-2 min-w-0 @sm:col-span-1 @sm:self-end"><slot /></div>
    </div>
    <ActiveLoan
      v-if="item.active_loan"
      :loan="item.active_loan"
      :editable="editable"
      @give-back="returnLoan"
    />
    <HeroStats
      :release="item.release"
      :fields="['game.time_main', 'game.critic_score']"
      :extra="addonFigures"
    />
  </header>
  <TakeCoverDialog
    v-if="findingCover"
    v-model:open="findingCover"
    :target="{ release: item.release.id }"
    :item-id="item.id"
    :library-id="libraryId"
  />
</template>
