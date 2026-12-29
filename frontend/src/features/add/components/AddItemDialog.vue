<script setup lang="ts">
// Adding games, one after another, on two pages: enter one – by the camera, a hand scanner
// or typed –, then pick it from what the search finds. They are collected in a list, where
// each can still be changed, and saved together; list and defaults are drawers.
import { useEventListener, useMediaQuery } from '@vueuse/core'
import { ArrowLeft, Camera, Check, Inbox, Info, ScanBarcode, Type, X } from '@lucide/vue'
import { computed, defineAsyncComponent, nextTick, ref, shallowRef, useId, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Spinner } from '@/components/ui/spinner'
import { useTree } from '@/features/explorer/composables/useItems'
import { useOwned, type Owned } from '@/features/library/composables/useOwned'
import ConfirmDialog from '@/components/app/ConfirmDialog.vue'
import PlatformIcon from '@/components/app/PlatformIcon.vue'
import { usePlatforms } from '@/features/library/composables/useReference'
import { keyboard } from '@/lib/keyboard'
import { focusStill, hideKeyboard, tapStill, touchOnly } from '@/lib/viewport'
import { useAuthStore } from '@/stores/auth'
import { useUiStore, type AddDestination, type AddField } from '@/stores/ui'
import { isOwned, useAddRound, type Draft } from '../composables/useAddRound'
import { useGameSearch } from '../composables/useGameSearch'
import { emptyDetails } from '../composables/useItemDetails'
import { releaseOption, type GameOption } from '../lib/games'
import AddDefaults from './AddDefaults.vue'
import AddDrawer from './AddDrawer.vue'
import DefaultsSummary from './DefaultsSummary.vue'
import DraftList from './DraftList.vue'
import EntryEdit from './EntryEdit.vue'
import GameResults from './GameResults.vue'
import OwnGame from './OwnGame.vue'

const CameraScanner = defineAsyncComponent(() => import('./CameraScanner.vue'))

const { t } = useI18n()
const ui = useUiStore()
const auth = useAuthStore()
const router = useRouter()
const fieldId = useId()
// Phones scan with the camera; a computer rather has a scanner that types.
const compact = useMediaQuery('(max-width: 639.98px)')
const libraryId = computed(() => ui.addLibraryId ?? '')

/** `enter` a barcode or title, then `pick` the game. */
const page = ref<'enter' | 'pick'>('enter')
const drawer = ref<'defaults' | 'list' | null>(null)
/** Of the list: the one being changed. */
const editing = ref<Draft | null>(null)
const query = ref('')
const platformId = ref('')
const ownOpen = ref(false)
const cameraOn = ref(false)
const tab = ref<AddField>('title')
const field = ref<{ $el: HTMLInputElement } | null>(null)
const details = ref(emptyDetails())
const destination = ref<AddDestination | ''>('')

const round = useAddRound({
  libraryId,
  userId: () => String(auth.user?.id ?? ''),
  details,
  destination,
})
const { drafts, listError, latest, scanned, scanError, saving, savingId, notes } = round
const collection = useOwned(libraryId)
/** What the library had before saving: a game just being saved isn't a second copy of itself. */
const owned = shallowRef<Owned>()
watch(
  [collection.data, saving],
  ([now, busy]) => {
    if (!busy) owned.value = now
  },
  { immediate: true },
)

const platformList = usePlatforms()
const platforms = computed(() => platformList.data.value ?? [])
const platform = computed(() => platforms.value.find((p) => p.id === platformId.value) ?? null)
const tree = useTree(libraryId, {
  groupBy: ['platform.name'],
  q: '',
  filters: [],
  where: [],
  match: 'all',
})
/** The platforms this library has most games for. */
const frequent = computed(() => {
  const counts = new Map(tree.data.value?.nodes.map((n) => [n.key, n.count]))
  const count = (id: string) => counts.get(id) ?? 0
  return [...platforms.value].sort((a, b) => count(b.id) - count(a.id)).slice(0, 3)
})

/** The scanned barcode has an answer of its own to show instead of the search. */
const asking = computed(
  () => scanned.value?.state === 'listed' || scanned.value?.state === 'choose',
)
/** Both pages share one field: on a phone the keyboard would close if each had its own. */
const takesCode = computed(() => page.value === 'enter' && tab.value === 'code')
const search = useGameSearch(
  () => (page.value === 'pick' ? query.value : ''),
  platformId,
  platforms,
)

function reset() {
  round.load()
  page.value = 'enter'
  drawer.value = null
  query.value = ''
  platformId.value = ''
  ownOpen.value = false
  // What is on its way has no box to scan yet.
  const upcoming = ui.addDestination === 'track'
  cameraOn.value = !upcoming && (ui.addMode === 'scan' || (ui.addCamera ?? compact.value))
  tab.value = upcoming ? 'title' : ui.addField
  details.value = emptyDetails()
  destination.value = ui.addDestination ?? ''
}
watch(
  () => ui.addOpen,
  (open) => open && reset(),
  { immediate: true },
)
watch(query, (text) => {
  ownOpen.value = false
  if (text.trim() && !takesCode.value) page.value = 'pick'
})
watch(drawer, (now) => {
  if (now) return
  // Not while it still slides down.
  setTimeout(() => {
    if (!drawer.value) editing.value = null
  }, 300)
  if (!touchOnly()) void nextTick(focusField)
})

function setCamera(on: boolean) {
  cameraOn.value = on
  ui.addCamera = on
}

function setTab(value: AddField) {
  tab.value = value
  ui.addField = value
  query.value = ''
  round.dropCode()
}

/** Called right in a tap's handler, this keeps a phone's keyboard open. */
function focusField() {
  if (field.value) focusStill(field.value.$el)
}

// In the drawers too: they are inside the dialog.
useEventListener(document, 'touchend', (event) => {
  if (event.target instanceof Element && event.target.closest('.add-dialog')) tapStill(event)
})

/** Ready for typing and hand scanners – but no keyboard over a phone's camera. */
function onOpenFocus(event: Event) {
  event.preventDefault()
  if (!touchOnly()) focusField()
}

/** Back to the first page, ready for the next game. */
function next() {
  page.value = 'enter'
  query.value = ''
  focusField()
}

/** Another game after all: what was scanned goes with it. */
function back() {
  round.dropCode()
  next()
}

function onEscape(event: Event) {
  if (!drawer.value && page.value !== 'pick') return
  event.preventDefault()
  if (drawer.value) setDrawer(drawer.value, false)
  else back()
}

function clear() {
  query.value = ''
  focusField()
}

function add(option: GameOption) {
  round.add(option)
  next()
}

async function scan(code: string) {
  const unnamed = await round.scan(code)
  if (!unnamed) return
  query.value = ''
  page.value = 'pick'
  focusField()
}

function onDetect(code: string) {
  // It stays on behind the search and the drawers, ready for the next game.
  if (page.value === 'enter' && !drawer.value && !scanned.value) void scan(code)
}

function submit() {
  if (takesCode.value) {
    // Article numbers are in capitals.
    const code = query.value.toUpperCase()
    query.value = ''
    void scan(code)
    return
  }
  // Only when there is nothing to choose: Enter must not add a game by accident.
  const [game, ...others] = search.settled.value ? search.games.value : []
  const [option, ...more] = game?.options ?? []
  if (option && !others.length && !more.length) add(option)
  else hideKeyboard()
}

/** Asked before the dialog closes: the list is kept, a game in hand isn't. */
const leaving = ref(false)
const unfinished = computed(() => page.value === 'pick' || !!scanned.value)
const leavingText = computed(() => {
  const n = drafts.value.length
  const list = listError.value ? 'add.leave.unkept' : 'add.leave.kept'
  return [n && t(list, { n }, n), unfinished.value && t('add.leave.lost')].filter(Boolean).join(' ')
})

function close() {
  // What is being saved comes from the list on screen.
  if (saving.value) return
  if (drafts.value.length || unfinished.value) leaving.value = true
  else ui.addOpen = false
}

function leave() {
  leaving.value = false
  ui.addOpen = false
}

async function save() {
  hideKeyboard()
  const n = await round.save()
  if (n) toast.success(t('add.saved', { n }, n))
  if (n && !drafts.value.length && !notes.value.length) ui.addOpen = false
}

function change(draft: Draft) {
  round.update(draft)
  editing.value = null
}

function setDrawer(name: 'defaults' | 'list', open: boolean) {
  // What is being saved comes from the list on screen.
  if (!saving.value) drawer.value = open ? name : null
}

function toFullForm() {
  const title = query.value.trim()
  const barcode = scanned.value?.code
  ui.addOpen = false
  void router.push({ name: 'release-new', query: { title, ...(barcode && { barcode }) } })
}
</script>

<template>
  <Dialog :open="ui.addOpen" @update:open="(open) => open || close()">
    <DialogContent
      data-testid="add-dialog"
      :show-close-button="false"
      class="add-dialog flex h-dvh max-h-dvh w-full max-w-full flex-col gap-0 overflow-clip rounded-none p-0 max-sm:top-(--vv-top) max-sm:translate-y-0 max-sm:shadow-[0_0_0_100lvh_var(--popover)] sm:h-[min(85dvh,42rem)] sm:max-w-2xl sm:rounded-2xl"
      @open-auto-focus="onOpenFocus"
      @escape-key-down="onEscape"
    >
      <header
        :inert="!!drawer"
        class="low-hidden flex h-14 shrink-0 items-center gap-2 border-b bg-muted px-4 sm:px-6"
      >
        <div class="min-w-0 flex-1">
          <DialogTitle class="truncate text-lg font-semibold tracking-tight">
            {{ t('add.title') }}
          </DialogTitle>
          <DialogDescription class="sr-only">{{ t('add.description') }}</DialogDescription>
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          class="-mr-2 shrink-0"
          :aria-label="t('actions.close')"
          data-testid="add-close"
          @click="close"
        >
          <X class="size-4" />
        </Button>
      </header>

      <Tabs
        v-bind="{ inert: !!drawer }"
        :model-value="tab"
        class="above-keys flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto pt-3"
        :class="page === 'enter' ? 'page-enter has-bar' : 'page-pick'"
        @update:model-value="(v) => setTab(v as AddField)"
      >
        <template v-if="page === 'enter'">
          <!-- The barcode's game is known, but needs an answer. -->
          <section
            v-if="scanned && asking"
            class="mx-4 grid shrink-0 gap-3 rounded-xl border bg-card p-4 sm:mx-6"
            data-testid="scanned-known"
          >
            <h3 class="font-medium">
              {{ t(scanned.state === 'listed' ? 'add.scanned.listed' : 'add.scanned.choose') }}
            </h3>
            <template v-if="scanned.state === 'listed'">
              <p class="font-mono text-xs text-muted-foreground tabular-nums">{{ scanned.code }}</p>
              <div class="grid grid-cols-2 gap-2">
                <Button type="button" class="pointer-coarse:h-11" @click="back">
                  {{ t('add.scanned.next') }}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  class="pointer-coarse:h-11"
                  data-testid="add-another"
                  @click="(round.addAgain(), next())"
                >
                  {{ t('add.scanned.another') }}
                </Button>
              </div>
            </template>
            <template v-else>
              <Button
                v-for="r in scanned.known"
                :key="r.id"
                type="button"
                variant="outline"
                class="h-auto min-h-11 justify-start text-left whitespace-normal"
                data-testid="known-release"
                @click="add(releaseOption(r))"
              >
                {{
                  [
                    r.title,
                    r.platform.short_name || r.platform.name,
                    t(`choices.region.${r.region}`),
                    r.edition,
                  ]
                    .filter(Boolean)
                    .join(' · ')
                }}
              </Button>
              <Button type="button" variant="ghost" @click="back">
                {{ t('add.scanned.remove') }}
              </Button>
            </template>
          </section>
        </template>

        <div v-if="page === 'pick'" class="flex shrink-0 items-center gap-1 px-4 sm:px-6">
          <Button
            type="button"
            variant="ghost"
            size="icon"
            class="-my-1 -ml-2 shrink-0"
            :aria-label="t('actions.back')"
            data-testid="page-back"
            @click="back"
          >
            <ArrowLeft class="size-4" />
          </Button>
          <h3 class="min-w-0 flex-1 truncate font-medium">{{ t('add.field.which') }}</h3>
          <!-- Only games for this platform are listed. -->
          <span
            v-if="platform"
            class="flex shrink-0 items-center gap-1.5 text-xs text-muted-foreground"
            data-testid="pick-platform"
          >
            <PlatformIcon :platform="platform" fallback="symbol" class="size-4" />
            {{ platform.short_name || platform.name }}
          </span>
        </div>

        <section
          v-show="page === 'enter' && !asking"
          class="low-hidden mx-4 shrink-0 overflow-hidden rounded-xl border bg-card sm:mx-6"
        >
          <label class="flex h-11 items-center gap-2.5 px-3 text-sm font-medium">
            <Camera class="size-4 text-muted-foreground" />
            <span class="flex-1">{{ t('add.field.camera') }}</span>
            <Switch
              :model-value="cameraOn"
              data-testid="camera-toggle"
              @update:model-value="setCamera"
            />
          </label>
          <!-- Stays on behind the second page, ready for the next game. -->
          <div v-if="cameraOn && ui.addOpen" class="camera-box">
            <CameraScanner fill @detect="onDetect" />
          </div>
        </section>

        <div v-show="page === 'enter'" class="shrink-0 px-4 sm:px-6">
          <TabsList
            class="w-full group-data-horizontal/tabs:h-11"
            :aria-label="t('add.tabs.label')"
          >
            <TabsTrigger value="code" as-child data-testid="tab-code"
              ><button type="button" @click="focusField">
                <ScanBarcode />{{ t('add.tabs.code') }}
              </button></TabsTrigger
            >
            <TabsTrigger value="title" as-child data-testid="tab-title"
              ><button type="button" @click="focusField">
                <Type />{{ t('add.tabs.title') }}
              </button></TabsTrigger
            >
          </TabsList>
        </div>

        <TabsContent
          :value="tab"
          class="flex flex-col gap-3"
          :class="page === 'pick' ? 'min-h-0 flex-1' : 'flex-none pb-3'"
        >
          <p
            v-if="scanned && !asking"
            class="mx-4 flex shrink-0 items-center gap-2.5 rounded-lg bg-success/10 px-3 py-2 text-sm sm:mx-6"
            role="status"
            data-testid="scanned"
          >
            <Spinner v-if="scanned.state === 'looking'" class="shrink-0" />
            <ScanBarcode v-else class="size-4 shrink-0 text-success" />
            <span class="font-medium">{{ t('add.scanned.title') }}</span>
            <span class="min-w-0 truncate font-mono text-xs tabular-nums">{{ scanned.code }}</span>
          </p>
          <Alert
            v-if="scanError"
            variant="destructive"
            class="mx-4 w-auto sm:mx-6"
            data-testid="scan-error"
          >
            <AlertDescription>{{ scanError }}</AlertDescription>
          </Alert>

          <form
            class="grid shrink-0 gap-1.5 px-4 sm:px-6"
            role="search"
            data-testid="search-form"
            @submit.prevent="submit"
          >
            <label :for="fieldId" class="sr-only">
              {{ t(takesCode ? 'add.field.code' : 'add.field.search') }}
            </label>
            <div class="relative">
              <Input
                v-bind="takesCode ? keyboard.code : keyboard.search"
                :id="fieldId"
                ref="field"
                v-model="query"
                class="h-11 pr-28 text-base"
                autocomplete="off"
                enterkeyhint="search"
                data-testid="search-input"
                :placeholder="t(takesCode ? 'add.field.codeExample' : 'add.field.title')"
              />
              <Button
                v-if="query && takesCode"
                type="submit"
                size="sm"
                class="absolute top-1/2 right-1.5 -translate-y-1/2"
                data-testid="use-code"
              >
                {{ t('add.settings.apply') }}
              </Button>
              <Button
                v-else-if="query"
                type="button"
                variant="ghost"
                size="icon"
                class="absolute top-1/2 right-1 -translate-y-1/2"
                :aria-label="t('add.field.clear')"
                data-testid="clear-query"
                @click="clear"
              >
                <X class="size-4" />
              </Button>
            </div>
          </form>

          <!-- A known barcode never leaves this page: say what it was. -->
          <p
            v-if="page === 'enter' && latest && !scanned"
            :key="latest.id"
            class="add-pop mx-4 flex shrink-0 items-center gap-2.5 rounded-lg bg-success/10 px-3 py-2 text-sm sm:mx-6"
            role="status"
            data-testid="latest"
          >
            <Check class="size-4 shrink-0 text-success" />
            <span class="min-w-0">
              <span class="block truncate font-medium">{{ latest.title }}</span>
              <span class="block text-xs text-muted-foreground">
                {{ latest.platform.short_name || latest.platform.name }} ·
                {{ t(isOwned(latest, owned) ? 'add.list.owned' : 'add.list.added') }}
              </span>
            </span>
          </p>

          <div v-if="page === 'pick'" class="min-h-0 flex-1 overflow-y-auto px-4 pb-4 sm:px-6">
            <template v-if="query.trim()">
              <GameResults :games="search.games.value" :owned="owned" @add="add" />
              <p
                v-if="search.searching.value"
                class="flex items-center gap-2 py-3 text-sm text-muted-foreground"
                role="status"
              >
                <Spinner />{{ t('add.results.searching') }}
              </p>
              <template v-else-if="search.settled.value">
                <p
                  v-if="search.error.value"
                  class="py-2 text-sm text-destructive"
                  role="alert"
                  data-testid="search-error"
                >
                  {{ search.error.value }}
                </p>
                <div
                  v-if="!search.games.value.length"
                  class="grid justify-items-start gap-1 py-1"
                  data-testid="no-hits"
                >
                  <p class="font-medium">
                    {{
                      platform
                        ? t('add.results.noneOn', {
                            platform: platform.short_name || platform.name,
                          })
                        : t('add.results.none')
                    }}
                  </p>
                  <Button
                    v-if="platform"
                    type="button"
                    variant="link"
                    class="h-auto p-0 pointer-coarse:min-h-11"
                    data-testid="search-everywhere"
                    @click="platformId = ''"
                  >
                    {{ t('add.results.everywhere') }}
                  </Button>
                </div>
                <p
                  v-if="search.offline.value"
                  class="flex items-start gap-2 py-2 text-xs text-muted-foreground"
                  data-testid="igdb-off"
                >
                  <Info class="mt-0.5 size-3.5 shrink-0" />
                  <span>
                    {{ t('add.results.offline') }}
                    <RouterLink
                      v-if="auth.isAdmin"
                      :to="{ name: 'integrations' }"
                      class="font-medium text-primary hover:underline"
                      @click="ui.addOpen = false"
                    >
                      {{ t('add.results.offlineLink') }}
                    </RouterLink>
                  </span>
                </p>
                <OwnGame
                  v-if="ownOpen || !search.games.value.length"
                  :title="query.trim()"
                  :platform="platform"
                  :platforms="platforms"
                  :frequent="frequent"
                  @add="(p) => (round.addOwn(query.trim(), p), next())"
                  @full="toFullForm"
                />
                <Button
                  v-else
                  type="button"
                  variant="link"
                  class="h-auto p-0 py-2 pointer-coarse:min-h-11"
                  data-testid="own-open"
                  @click="ownOpen = true"
                >
                  {{ t('add.own.open') }}
                </Button>
              </template>
            </template>
          </div>
        </TabsContent>
      </Tabs>

      <AddDrawer
        v-show="page === 'enter'"
        :open="drawer === 'defaults'"
        name="defaults"
        side="left"
        class="low-hidden"
        :blocked="drawer === 'list'"
        :title="t('add.settings.title')"
        @update:open="(open) => setDrawer('defaults', open)"
      >
        <template #tab>
          <DefaultsSummary
            :library-id="libraryId"
            :platform="platform"
            :details="details"
            :upcoming="destination === 'track'"
          />
        </template>
        <!-- Not beside a game being changed: both have the same fields. -->
        <AddDefaults
          v-if="!editing"
          v-model:platform="platformId"
          v-model:details="details"
          v-model:destination="destination"
          :library-id="libraryId"
          :platforms="platforms"
          :frequent="frequent"
          @done="drawer = null"
        />
      </AddDrawer>
      <AddDrawer
        v-show="page === 'enter'"
        :open="drawer === 'list'"
        name="list"
        side="right"
        class="low-hidden"
        :blocked="drawer === 'defaults'"
        :title="t('add.list.title')"
        @update:open="(open) => setDrawer('list', open)"
      >
        <template #tab>
          <span class="relative shrink-0">
            <Inbox class="size-5 text-muted-foreground" />
            <span
              v-if="drafts.length"
              :key="drafts.length"
              class="add-pop tabular absolute -top-2 -left-2 min-w-5 rounded-full bg-primary px-1 text-center font-mono text-xs text-primary-foreground"
              data-testid="list-count"
              >{{ drafts.length }}</span
            >
          </span>
          <span class="min-w-0">
            <span class="block truncate font-medium">{{ t('add.list.title') }}</span>
            <span class="block truncate text-xs text-muted-foreground">
              {{ t('add.list.count', { n: drafts.length }, drafts.length) }}
            </span>
          </span>
        </template>
        <EntryEdit
          v-if="editing"
          :draft="editing"
          :library-id="libraryId"
          @back="editing = null"
          @change="change"
        />
        <template v-else>
          <div class="add-scroll mt-2 min-h-24 overflow-y-auto px-4 sm:px-6">
            <Alert v-if="listError" variant="destructive" class="mb-2" data-testid="list-error">
              <AlertDescription>{{ t('add.list.unkept') }} {{ listError }}</AlertDescription>
            </Alert>
            <DraftList
              v-if="drafts.length"
              :drafts="drafts"
              :library-id="libraryId"
              :owned="owned"
              :saving-id="savingId"
              @edit="(draft) => (editing = draft)"
              @remove="round.remove"
            />
            <p v-else class="py-4 text-sm text-muted-foreground" data-testid="list-empty">
              {{ t('add.list.empty') }}
            </p>
          </div>
          <footer
            v-if="drafts.length || notes.length"
            class="grid shrink-0 gap-2 border-t px-4 py-3 sm:px-6"
          >
            <p v-if="drafts.length" class="text-xs text-muted-foreground">
              {{ t('add.list.text') }}
            </p>
            <Alert v-if="notes.length" data-testid="save-notes">
              <AlertDescription>
                <p v-for="note in notes" :key="note">{{ note }}</p>
              </AlertDescription>
            </Alert>
            <Button
              v-if="drafts.length"
              type="button"
              class="w-full pointer-coarse:h-11"
              data-testid="save"
              :disabled="saving"
              @click="save"
            >
              <Spinner v-if="saving" />
              {{ saving ? t('add.saving', drafts.length) : t('add.save', drafts.length) }}
            </Button>
          </footer>
        </template>
      </AddDrawer>

      <ConfirmDialog
        v-model:open="leaving"
        :title="t('add.leave.title')"
        :description="leavingText"
        :confirm-label="t('actions.close')"
        @confirm="leave"
      />
    </DialogContent>
  </Dialog>
</template>

<!-- Not scoped: the dialog's box is another component's and gets no scope. -->
<style>
/* A phone's keyboard lies over the dialog, which keeps its size and place – nothing on the
 * first page moves when it comes and goes. Only what scrolls ends above it. */
@media (width < 40rem) {
  .add-dialog {
    --under-keys: max(0px, 100dvh - var(--vv-height, 100dvh));
  }
}
.above-keys {
  margin-bottom: var(--under-keys, 0);
}
/* The drawers' tabs are under the keyboard as well. */
.has-bar {
  margin-bottom: max(3.5rem, var(--under-keys, 0px));
}
.add-shade {
  position: absolute;
  inset: 0;
  z-index: 2;
  background: rgb(0 0 0 / 0.5);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.3s;
}
.add-shade[data-open='true'] {
  opacity: 1;
  pointer-events: auto;
}
/* Down, only the tab is left; it goes below the shade once it is there. */
.add-card {
  z-index: 1;
  transform: translateY(calc(100% - 3.5rem));
  transition:
    transform 0.3s ease-out,
    z-index 0s 0.3s;
}
.add-card[data-open='true'] {
  z-index: 3;
  transition: transform 0.3s ease-out;
}
.add-card[data-up='true'] {
  transform: none;
}
.add-tab {
  width: calc(50% - 1.25rem);
  margin-bottom: -1px;
  background: var(--muted);
}
.add-card[data-open='true'] .add-tab {
  background: var(--popover);
}
.camera-box {
  height: clamp(4.5rem, 100dvh - 33rem, 11rem);
}
.camera-box:has([data-testid='camera-error']) {
  height: auto;
}
/* What scrolls in a card fades out at its ends instead of being cut off. */
.add-scroll {
  padding-block: 1rem;
  mask-image: linear-gradient(transparent, #000 1rem calc(100% - 1rem), transparent);
}
@media (prefers-reduced-motion: no-preference) {
  .page-pick {
    animation: add-next 0.2s;
  }
  .page-enter {
    animation: add-back 0.2s;
  }
  .add-pop {
    animation: add-pop 0.3s;
  }
}
@keyframes add-next {
  from {
    opacity: 0;
    transform: translateX(2rem);
  }
}
@keyframes add-back {
  from {
    opacity: 0;
    transform: translateX(-2rem);
  }
}
@keyframes add-pop {
  from {
    opacity: 0;
    transform: scale(0.6);
  }
}
@media (prefers-reduced-motion: reduce) {
  .add-shade,
  .add-card {
    transition: none !important;
  }
}
/* Landscape phones and tablets: a box that fits above the keyboard. */
@media (pointer: coarse) and (width >= 40rem) {
  .add-dialog {
    top: calc(var(--vv-top, 0px) + var(--vv-height, 100dvh) / 2);
    height: min(var(--vv-height, 100dvh) - 1rem, 42rem);
  }
  @media (height < 30rem) {
    .add-dialog:has([data-testid='search-input']:focus) .low-hidden {
      display: none;
    }
  }
}
</style>
