import { Monitor, Moon, Sun } from '@lucide/vue'
import type { Theme } from '@/stores/ui'

export const THEMES: { value: Theme; icon: typeof Sun }[] = [
  { value: 'system', icon: Monitor },
  { value: 'light', icon: Sun },
  { value: 'dark', icon: Moon },
]
