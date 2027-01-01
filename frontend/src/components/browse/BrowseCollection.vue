<script setup lang="ts" generic="T, K extends string">
import { useElementSize, useMediaQuery } from '@vueuse/core'
import { ArrowDown, ArrowUp, ChevronsUpDown } from '@lucide/vue'
import { computed, ref, useTemplateRef, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { RouterLink } from 'vue-router'
import CoverImage from '@/components/app/CoverImage.vue'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { framedAspect } from '@/lib/coverFrame'
import { cn } from '@/lib/utils'
import type { BrowseLayout, GridSize, ListColumns } from '@/stores/ui'
import SectionHeading from './SectionHeading.vue'
import BrowseRow from './BrowseRow.vue'
import BrowseTree from './BrowseTree.vue'
import { evenWidth, justify } from './justify'
import { slideSections } from './slideSections'
import { useGradual } from './useGradual'
import { linkTo, partsOf, type Group, type Sort, type Source, type TreeNode } from './source'

/**
 * Entries of any kind as a grid, a list, a table or a tree, in sections if there are any – the one
 * way the app lists things. What the entries are says `source`; sorting, splitting up and
 * loading are the page's (`useBrowse`, if all of them are in the browser). What only some
 * entries have goes into the slots.
 */
const props = defineProps<{
  source: Source<T, K>
  groups: Group<T>[]
  /** How wide the table's column with buttons is; for more than the ⋮. */
  actionsClass?: string
  /** How many columns a list has – on a phone always one. */
  columns?: ListColumns
  /** The same entries inside one another, for the layout of that name. */
  tree?: TreeNode<T>[]
  fields: readonly K[]
  layout: BrowseLayout
  /** Of the pictures, in the grid or the list. */
  size: GridSize
  pending?: boolean
  selectedId?: string
  /** The column the table is sorted by, if any. */
  sort?: Sort<K> | null
}>()
const emit = defineEmits<{
  open: [entry: T, event: MouseEvent | KeyboardEvent]
  sortBy: [key: K]
  toggle: [key: string]
}>()
defineSlots<{
  /** Instead of a cover: fills the tile, or the box in front of a row. */
  picture?: (props: { entry: T; place: 'tile' | 'row' }) => unknown
  /** On a tile's picture. */
  overlay?: (props: { entry: T }) => unknown
  /** In front of a row's fields. */
  badge?: (props: { entry: T; size: GridSize }) => unknown
  /** After the title in the table, at the end of a small row. */
  mark?: (props: { entry: T; place: 'table' | 'row' }) => unknown
  cell?: (props: { entry: T; field: K; text: string }) => unknown
  /** Buttons beside an entry, apart from the link to it; on a tile there is room for one. */
  actions?: (props: { entry: T; place: 'tile' | 'row' | 'table' }) => unknown
  /** Shown when there are no entries. */
  empty?: () => unknown
}>()
const { t } = useI18n()
const desktop = useMediaQuery('(min-width: 1024px)')

const root = useTemplateRef<HTMLElement>('root')
const { width } = useElementSize(root)
defineExpose({ width })

/** What had to be loaded fades in when it's there: by then the page itself has long done so. */
const waited = ref(false)
watch(
  () => props.pending,
  (pending) => pending && (waited.value = true),
  { immediate: true },
)

const shown = useGradual(
  () => props.groups,
  () => !!props.pending,
)

/** Target cover height per row for S/M/L; the phone gets a bit less. */
const rowHeight = computed(() => {
  const base = { s: 140, m: 200, l: 270 }[props.size]
  return desktop.value ? base : Math.round(base * 0.8)
})
const GAP = 8
/** How wide a list's column is at least, in rem. */
const COLUMN = { s: 18, m: 24, l: 34 }
/** No column of a list gets narrower than that, in rem. */
const NARROWEST = 10
const PADDING = 12
/** The tiles' widths: covers in justified rows, everything else in even ones. */
const widths = computed(
  () =>
    new Map(
      props.groups
        .flatMap((group) => group.groups ?? [group])
        .map(({ key, entries }) => [key, widthsOf(entries)]),
    ),
)
function widthsOf(entries: readonly T[]): number[] {
  const { cover } = props.source
  // Before the list is measured (and in tests), lay out as if it were wide enough.
  const space = width.value || entries.length * rowHeight.value
  if (!cover) {
    const even = evenWidth(space, rowHeight.value * 0.9 + PADDING, GAP)
    return entries.map(() => even)
  }
  const aspects = entries.map((entry) => {
    const { aspect, frame } = cover(entry)
    return framedAspect(aspect ?? 5 / 7, frame)
  })
  return justify(aspects, { width: space, rowHeight: rowHeight.value, gap: GAP, padding: PADDING })
}

const line = (entry: T) =>
  partsOf(props.source, props.fields, entry)
    .map(({ text }) => text)
    .join(' · ')
const cell = (key: K, entry: T) => (props.source.cell ?? props.source.text)(key, entry)
/** A list's columns: as many as there is room for, or the number picked – fewer only where they
 * would get too narrow to read. */
const listGrid = computed(() => {
  const { columns = 1, size } = props
  if (columns === 1) return undefined
  const width =
    columns === 'auto'
      ? `${COLUMN[size]}rem`
      : `max(${NARROWEST}rem, (100% - ${(columns - 1) * 1.5}rem) / ${columns} - 0.1px)`
  return `repeat(auto-fill, minmax(min(100%, ${width}), 1fr))`
})
/** The table's columns, as wide as their longest text needs – the same in every section, or
 * each would line up by itself. A table with room to spare widens them all alike. */
const columnWidths = computed(() => {
  if (props.layout !== 'table') return []
  const entries = props.groups.flatMap((group) =>
    (group.groups ?? [group]).flatMap((g) => g.entries),
  )
  const { source } = props
  return [source.titleKey, ...props.fields].map((key, index) => {
    const longest = Math.max(
      // With the arrow that says how it's sorted.
      source.label(key).length + 4,
      ...entries.map((entry) => (index ? cell(key, entry) : source.title(entry)).length),
    )
    return `${Math.min(longest, index ? 28 : 40) * 0.47 + 1}rem`
  })
})
const toggle = (key: string) => void slideSections(root.value, () => emit('toggle', key))
const ariaSort = (key: K) =>
  props.sort?.key === key ? (props.sort.desc ? 'descending' : 'ascending') : undefined
</script>

<template>
  <div v-if="pending" class="flex flex-wrap gap-3">
    <Skeleton
      v-for="slot in 12"
      :key="slot"
      class="aspect-[5/7] rounded-md"
      :style="{ width: `${rowHeight * 0.71}px` }"
    />
  </div>
  <slot v-else-if="!groups.some((g) => g.heading || g.entries.length)" name="empty" />
  <div v-else ref="root" :class="waited && 'arrive'">
    <BrowseTree
      v-if="layout === 'tree'"
      class="-mx-4 md:mx-0"
      :source="source"
      :nodes="tree ?? []"
      :fields="fields"
      :size="size"
      :selected-id="selectedId"
      data-testid="item-tree"
      @open="(entry, event) => emit('open', entry, event)"
      @toggle="toggle"
    >
      <template v-if="$slots.picture" #picture="slot"
        ><slot name="picture" v-bind="slot"
      /></template>
      <template v-if="$slots.badge" #badge="slot"><slot name="badge" v-bind="slot" /></template>
      <template v-if="$slots.mark" #mark="slot"><slot name="mark" v-bind="slot" /></template>
      <template v-if="$slots.actions" #actions="slot"
        ><slot name="actions" v-bind="slot"
      /></template>
    </BrowseTree>
    <template v-else>
      <section
        v-for="outer in shown"
        :key="outer.key"
        class="relative"
        :data-testid="outer.heading ? 'item-section' : undefined"
        :data-section="outer.heading && outer.key"
      >
        <SectionHeading
          v-if="outer.heading"
          :heading="outer.heading"
          :open="outer.open"
          :layout="layout"
          :size="size"
          @toggle="toggle(outer.key)"
        />
        <!-- The room below belongs to what folds, so folded-in sections stand close together. What
           folds fades as one piece – never tile by tile –, the rest glides. -->
        <Transition enter-active-class="fold-in" leave-active-class="fold-away">
          <div v-if="outer.open" :class="outer.heading && (outer.groups ? 'pb-3' : 'pb-8')">
            <!-- A section without others in it is its own only part. -->
            <component
              :is="outer.groups ? 'section' : 'div'"
              v-for="group in outer.groups ?? [outer]"
              :key="group.key"
              class="relative"
              :data-testid="outer.groups ? 'inner-section' : undefined"
              :data-section="outer.groups && group.key"
            >
              <SectionHeading
                v-if="outer.groups && group.heading"
                inner
                :heading="group.heading"
                :open="group.open"
                :layout="layout"
                :size="size"
                @toggle="toggle(group.key)"
              />
              <Transition enter-active-class="fold-in" leave-active-class="fold-away">
                <div v-if="group.open" :class="outer.groups && 'pb-5'">
                  <div
                    v-if="layout === 'grid'"
                    class="flex flex-wrap items-start gap-x-2 gap-y-3"
                    :class="!outer.heading && 'rise'"
                    data-testid="item-grid"
                    :data-row-height="rowHeight"
                  >
                    <div
                      v-for="(entry, index) in group.entries"
                      :key="source.id(entry)"
                      class="group/tile relative flex min-w-0"
                    >
                      <component
                        :is="source.to ? RouterLink : 'button'"
                        v-bind="linkTo(source, entry)"
                        data-testid="item-card"
                        :style="{ width: `${widths.get(group.key)?.[index] ?? rowHeight}px` }"
                        :data-item-id="source.id(entry)"
                        :aria-current="source.id(entry) === selectedId || undefined"
                        class="group/card flex min-w-0 flex-col gap-2 rounded-lg p-1.5 text-left transition hover:bg-accent/50 active:scale-[0.98] focus-visible:ring-[3px] focus-visible:ring-ring/40 focus-visible:outline-none"
                        :class="
                          source.id(entry) === selectedId && 'bg-accent ring-2 ring-primary/50'
                        "
                        @click="(event: MouseEvent) => emit('open', entry, event)"
                      >
                        <div class="relative">
                          <CoverImage
                            v-if="source.cover"
                            v-bind="source.cover(entry)"
                            :title="source.title(entry)"
                            class="w-full shadow-sm transition group-hover/card:-translate-y-0.5 group-hover/card:shadow-md"
                          />
                          <div
                            v-else
                            class="grid aspect-[4/3] w-full grid-cols-1 grid-rows-1 overflow-hidden rounded-md shadow-sm transition group-hover/card:-translate-y-0.5 group-hover/card:shadow-md"
                          >
                            <slot name="picture" :entry="entry" place="tile" />
                          </div>
                          <slot name="overlay" :entry="entry" />
                        </div>
                        <div class="min-w-0 px-0.5">
                          <p class="line-clamp-2 text-[13px] leading-snug font-medium">
                            {{ source.title(entry) }}
                          </p>
                          <p class="truncate font-mono text-[11px] text-muted-foreground">
                            {{ line(entry) || '—' }}
                          </p>
                        </div>
                      </component>
                      <!-- With a mouse it comes with the pointer, else it's always there. -->
                      <div
                        v-if="$slots.actions"
                        class="absolute top-2.5 right-2.5 rounded-md bg-background/85 opacity-0 shadow-sm transition-opacity group-hover/tile:opacity-100 focus-within:opacity-100 has-[[data-state=open]]:opacity-100 pointer-coarse:opacity-100"
                      >
                        <slot name="actions" :entry="entry" place="tile" />
                      </div>
                    </div>
                  </div>

                  <!-- On a phone the lines between the entries reach from edge to edge. -->
                  <ul
                    v-else-if="layout === 'list' && group.entries.length"
                    class="-mx-4 md:mx-0"
                    :class="listGrid ? 'grid gap-x-6 md:grid-cols-(--list-columns)' : 'divide-y'"
                    :style="listGrid && { '--list-columns': listGrid }"
                    data-testid="item-list"
                  >
                    <li
                      v-for="entry in group.entries"
                      :key="source.id(entry)"
                      class="min-w-0"
                      :class="listGrid && 'border-b'"
                    >
                      <BrowseRow
                        :source="source"
                        :entry="entry"
                        :fields="fields"
                        :size="size"
                        :selected="source.id(entry) === selectedId"
                        @open="(event) => emit('open', entry, event)"
                      >
                        <template v-if="$slots.picture" #picture="slot"
                          ><slot name="picture" v-bind="slot"
                        /></template>
                        <template v-if="$slots.badge" #badge="slot"
                          ><slot name="badge" v-bind="slot"
                        /></template>
                        <template v-if="$slots.mark" #mark="slot"
                          ><slot name="mark" v-bind="slot"
                        /></template>
                        <template v-if="$slots.actions" #actions="slot"
                          ><slot name="actions" v-bind="slot"
                        /></template>
                      </BrowseRow>
                    </li>
                  </ul>

                  <div
                    v-else-if="layout === 'table' && group.entries.length"
                    class="overflow-x-auto rounded-lg border bg-card"
                  >
                    <Table class="table-fixed text-[13px]">
                      <TableHeader>
                        <TableRow class="font-mono text-[11px] tracking-wider uppercase">
                          <TableHead
                            v-for="(key, index) in [source.titleKey, ...fields]"
                            :key="key"
                            :aria-sort="ariaSort(key)"
                            :style="{ width: columnWidths[index] }"
                            :class="source.numeric(key) && 'text-right'"
                            :data-testid="`column-${key}`"
                          >
                            <button
                              type="button"
                              class="group/sort inline-flex items-center gap-1 uppercase hover:text-foreground"
                              :class="sort?.key === key && 'text-foreground'"
                              :data-testid="`sort-by-${key}`"
                              @click="emit('sortBy', key)"
                            >
                              {{ source.label(key) }}
                              <ArrowUp v-if="sort?.key === key && !sort.desc" class="size-3" />
                              <ArrowDown v-else-if="sort?.key === key" class="size-3" />
                              <ChevronsUpDown
                                v-else
                                class="size-3 opacity-0 transition-opacity group-hover/sort:opacity-60"
                              />
                            </button>
                          </TableHead>
                          <TableHead v-if="$slots.actions" :class="actionsClass ?? 'w-14'"
                            ><span class="sr-only">{{ t('browse.actions') }}</span></TableHead
                          >
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        <TableRow
                          v-for="entry in group.entries"
                          :key="source.id(entry)"
                          data-testid="item-table-row"
                          :data-item-id="source.id(entry)"
                          :data-state="source.id(entry) === selectedId ? 'selected' : undefined"
                          :class="source.to ? 'relative' : 'cursor-pointer'"
                          :tabindex="source.to ? undefined : 0"
                          @click="(event: MouseEvent) => source.to || emit('open', entry, event)"
                          @keydown.enter="
                            (event: KeyboardEvent) => source.to || emit('open', entry, event)
                          "
                        >
                          <TableCell class="font-medium">
                            <span class="flex items-center gap-1.5">
                              <!-- The link covers the whole row. -->
                              <RouterLink
                                v-if="source.to"
                                :to="source.to(entry)"
                                class="truncate after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:ring-2 focus-visible:after:ring-ring/50"
                                >{{ source.title(entry) }}</RouterLink
                              >
                              <span v-else class="truncate">{{ source.title(entry) }}</span>
                              <slot name="mark" :entry="entry" place="table" />
                            </span>
                          </TableCell>
                          <TableCell
                            v-for="key in fields"
                            :key="key"
                            :class="
                              cn(
                                'truncate',
                                source.mono(key) && 'tabular font-mono text-xs',
                                source.numeric(key) && 'text-right',
                              )
                            "
                          >
                            <slot name="cell" :entry="entry" :field="key" :text="cell(key, entry)">
                              {{ cell(key, entry) || '—' }}
                            </slot>
                          </TableCell>
                          <!-- Above the link that covers the row, and in sight when the table is wider. -->
                          <TableCell
                            v-if="$slots.actions"
                            class="sticky right-0 z-10 bg-card py-0.5 text-right"
                          >
                            <slot name="actions" :entry="entry" place="table" />
                          </TableCell>
                        </TableRow>
                      </TableBody>
                    </Table>
                  </div>
                </div>
              </Transition>
            </component>
          </div>
        </Transition>
      </section>
    </template>
  </div>
</template>
