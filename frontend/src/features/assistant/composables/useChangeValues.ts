import { useI18n } from 'vue-i18n'
import { useChoiceLabel } from '@/lib/itemFields'

const LABELS: Record<string, string> = {
  first_release_date: 'itemFields.game.first_release',
  modes: 'itemFields.game.modes',
  perspectives: 'itemFields.game.perspectives',
  release_title: 'fields.title',
  copy_title: 'fields.title',
  release_developers: 'fields.developers',
  players_offline: 'itemFields.release.players_offline',
  players_online: 'itemFields.release.players_online',
}
const CHOICES: Record<string, string> = {
  modes: 'game_mode',
  perspectives: 'perspective',
  region: 'region',
  status: 'status',
  format: 'format',
  condition: 'condition',
  completeness: 'completeness',
}
const MONEY = ['purchase_price', 'current_value']
const DATES = ['release_date', 'first_release_date', 'acquired_on']

/** A proposed change in words: the field's label and its values as they read elsewhere. */
export function useChangeValues() {
  const { t, d, n } = useI18n()
  const choiceLabel = useChoiceLabel()
  const label = (field: string) => t(LABELS[field] ?? `fields.${field}`)
  function shown(field: string, value: string): string {
    if (CHOICES[field]) return choiceLabel(CHOICES[field], value)
    if (MONEY.includes(field)) return n(Number(value), 'currency')
    if (DATES.includes(field) && /^\d{4}-\d\d-\d\d$/.test(value))
      return d(new Date(`${value}T00:00:00`), 'short')
    return value === 'tba' ? 'TBA' : value
  }
  const joined = (field: string, values: { name: string }[]) =>
    values.map((value) => shown(field, value.name)).join(', ') || t('assistant.changes.empty')
  return { label, shown, joined }
}
