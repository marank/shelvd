import { computed, ref, toValue, watch, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'

const FORMATS: Record<string, string> = { jpg: 'JPEG', jpeg: 'JPEG', png: 'PNG', webp: 'WebP' }

/** What a stored picture is, asked of the picture itself: its size, format and file size.
 * "" = not known (yet). */
export function useImageFacts(src: MaybeRefOrGetter<string | null | undefined>) {
  const { n } = useI18n()
  const pixels = ref('')
  const bytes = ref(0)
  watch(
    () => toValue(src),
    (url) => {
      pixels.value = ''
      bytes.value = 0
      if (!url) return
      const current = () => toValue(src) === url
      const image = new Image()
      image.onload = () => {
        if (current()) pixels.value = `${image.naturalWidth} × ${image.naturalHeight} px`
      }
      image.src = url
      fetch(url, { method: 'HEAD' })
        .then((answer) => {
          if (answer.ok && current()) bytes.value = Number(answer.headers.get('content-length'))
        })
        .catch(() => undefined) // only a detail: the row stays empty
    },
    { immediate: true },
  )
  const format = computed(() => {
    const ending = toValue(src)?.split(/[?#]/)[0]?.split('.').at(-1)?.toLowerCase() ?? ''
    return FORMATS[ending] ?? ''
  })
  const size = computed(() => {
    if (!bytes.value) return ''
    if (bytes.value < 1_000_000) return `${n(Math.max(1, Math.round(bytes.value / 1000)))} kB`
    return `${n(Math.round(bytes.value / 100_000) / 10)} MB`
  })
  return { pixels, format, size }
}
