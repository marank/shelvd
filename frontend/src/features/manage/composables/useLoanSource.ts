import { useI18n } from 'vue-i18n'
import type { Loan } from '@/api/types'
import { localSource } from '@/components/browse/source'
import { usePlatforms } from '@/features/library/composables/useReference'
import { formatDate } from './format'

const STAGES = ['overdue', 'open', 'returned'] as const
const stageOf = (loan: Loan) =>
  loan.returned_on ? 'returned' : loan.overdue ? 'overdue' : ('open' as const)

/** What was lent, for the collection; where a loan stands is worked out (`stage`). */
export function useLoanSource() {
  const { t, locale } = useI18n()
  const platforms = usePlatforms()
  /** A loan only knows its platform's name. */
  const platformOf = ({ platform }: Loan) =>
    platforms.data.value?.find((p) => p.name === platform || p.short_name === platform) ?? {
      name: platform,
      short_name: platform,
      manufacturer: '',
    }
  const day = (label: string, says: string, value: (loan: Loan) => string | null) => ({
    label: t(`manage.loans.${label}`),
    text: (loan: Loan) => {
      const date = formatDate(value(loan), locale.value)
      return date && t(`manage.loans.${says}`, { date })
    },
    cell: (loan: Loan) => formatDate(value(loan), locale.value),
    sort: value,
    mono: true,
  })
  const source = localSource(
    {
      id: (loan: Loan) => loan.id,
      title: (loan) => loan.item_title,
      titleKey: 'game',
      to: (loan) => ({ name: 'item', params: { itemId: loan.item_id } }),
      cover: (loan) => ({
        src: loan.cover_url,
        aspect: loan.cover_aspect,
        frame: null,
        manufacturer: platformOf(loan).manufacturer,
      }),
    },
    () => ({
      game: { label: t('levels.work'), text: (loan: Loan) => loan.item_title },
      stage: {
        label: t('fields.status'),
        text: (loan: Loan) => t(`manage.loans.stages.${stageOf(loan)}`),
        sort: (loan: Loan) => STAGES.indexOf(stageOf(loan)),
        group: (loan: Loan) => {
          const key = stageOf(loan)
          return { key, label: t(`manage.loans.stages.${key}`), order: STAGES.indexOf(key) }
        },
      },
      borrower: {
        label: t('manage.loans.borrower'),
        text: (loan: Loan) => loan.borrower.name,
        group: ({ borrower }: Loan) => ({ key: borrower.id, label: borrower.name }),
      },
      platform: {
        label: t('fields.platform'),
        text: (loan: Loan) => loan.platform,
        group: (loan: Loan) => ({ key: loan.platform, label: platformOf(loan).name }),
      },
      lent: day('lentOn', 'since', (loan) => loan.lent_on),
      due: day('dueOn', 'until', (loan) => loan.due_on),
      returned: day('returnedOn', 'back', (loan) => loan.returned_on),
    }),
  )
  return { source, platformOf, stageOf }
}
