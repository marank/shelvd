import { useMediaQuery } from '@vueuse/core'

/** No room for a page's controls side by side: a phone. */
export const onNarrow = () => useMediaQuery('(max-width: 767.98px)')
