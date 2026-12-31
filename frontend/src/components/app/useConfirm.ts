import { computed, reactive, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { errorMessage } from '@/lib/errors'

/**
 * Asking before something happens to an entry (`ConfirmDialog`): `ask(entry)` opens the dialog,
 * `confirm` does it, says what `act` returns and closes; what goes wrong stays in the dialog.
 */
export function useConfirm<T>(act: (entry: T) => Promise<string>) {
  const { t } = useI18n()
  const entry = shallowRef<T | null>(null)
  const error = ref('')
  const busy = ref(false)
  const open = computed({
    get: () => entry.value !== null,
    set: (value) => {
      if (!value) entry.value = null
    },
  })
  function ask(about: T) {
    entry.value = about
    error.value = ''
  }
  async function confirm() {
    if (entry.value === null || busy.value) return
    error.value = ''
    busy.value = true
    try {
      toast.success(await act(entry.value))
      entry.value = null
    } catch (e) {
      error.value = errorMessage(e, t('errors.generic'))
    } finally {
      busy.value = false
    }
  }
  return reactive({ entry, error, busy, open, ask, confirm })
}
