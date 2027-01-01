import {
  BadgeCheck,
  CalendarDays,
  Disc3,
  Gamepad2,
  HandCoins,
  MapPin,
  Package,
  Receipt,
  Sparkles,
  Tags,
  TrendingUp,
  User,
  type LucideIcon,
} from '@lucide/vue'
import { useI18n } from 'vue-i18n'
import type { Item } from '@/api/types'
import { useFieldValue, type ItemFieldKey } from '@/lib/itemFields'

const ICONS = {
  'location.path': MapPin,
  'owner.name': User,
  'copy.status': BadgeCheck,
  'copy.format': Disc3,
  'copy.completeness': Package,
  'copy.condition': Sparkles,
  'play.status': Gamepad2,
  'copy.tags': Tags,
  'copy.acquired': CalendarDays,
  'copy.price': Receipt,
  'copy.value': TrendingUp,
  'copy.sold': HandCoins,
  'copy.sold_price': HandCoins,
} satisfies Partial<Record<ItemFieldKey, LucideIcon>>
/** What of a copy reads well as an icon and its value. */
export type CopyFact = keyof typeof ICONS

/** Facts of a copy as icon and text, those with a value: where it is, its state, what it
 * cost. Owned is the normal case: only what isn't says so. */
export function useCopyFacts() {
  const { n, d, t } = useI18n()
  const value = useFieldValue()
  /** The value against what was paid, e.g. "+12 %". */
  const change = (item: Item) => {
    const now = Number(item.current_value) || 0
    const paid = Number(item.purchase_price) || 0
    if (!now || !paid) return ''
    const percent = Math.round(((now - paid) / paid) * 100)
    return `${percent > 0 ? '+' : ''}${n(percent)} %`
  }
  /** When it was worth that. */
  const valued = (item: Item) =>
    item.valued_on ? t('items.page.valuedOn', { date: d(new Date(item.valued_on), 'short') }) : ''
  return (item: Item, fields: readonly CopyFact[]) =>
    fields
      .filter((field) => field !== 'copy.status' || item.status !== 'owned')
      .map((field) => {
        const text = value.parts(field, item.release, item).join(', ')
        const more =
          field === 'copy.value' ? [change(item), valued(item)].filter(Boolean).join(' · ') : ''
        return { field, icon: ICONS[field], text: text && more ? `${text} · ${more}` : text }
      })
      .filter((entry) => entry.text)
}
