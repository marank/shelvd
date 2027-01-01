import { computed, ref, toValue, watch, type MaybeRefOrGetter } from 'vue'
import { useI18n } from 'vue-i18n'

const FORMATS: Record<string, string> = { jpg: 'JPEG', jpeg: 'JPEG', png: 'PNG', webp: 'WebP' }

/** What a picture is, asked of the picture itself: its size, format and file size. One that
 * isn't stored yet is a `file` or comes through the server. "" = not known (yet). */
export function useImageFacts(
  src: MaybeRefOrGetter<string | null | undefined>,
  file: () => File | undefined = () => undefined,
) {
  const { n } = useI18n()
  const pixels = ref('')
  const bytes = ref(0)
  const type = ref('')
  watch(
    () => toValue(src),
    (url) => {
      pixels.value = ''
      bytes.value = file()?.size ?? 0
      type.value = file()?.type ?? ''
      if (!url) return
      const current = () => toValue(src) === url
      const image = new Image()
      image.onload = () => {
        if (current()) pixels.value = `${image.naturalWidth} × ${image.naturalHeight} px`
      }
      image.src = url
      if (file()) return
      // Stored ones are nginx's to answer; a preview has only a GET (the browser keeps it).
      fetch(url, { method: url.startsWith('/api/') ? 'GET' : 'HEAD' })
        .then((answer) => {
          if (!answer.ok || !current()) return
          bytes.value = Number(answer.headers.get('content-length'))
          type.value = answer.headers.get('content-type') ?? ''
        })
        .catch(() => undefined) // only a detail: the row stays empty
    },
    { immediate: true },
  )
  const format = computed(() => {
    const ending = toValue(src)?.split(/[?#]/)[0]?.split('.').at(-1)?.toLowerCase() ?? ''
    return FORMATS[ending] ?? FORMATS[type.value.replace('image/', '')] ?? ''
  })
  const size = computed(() => {
    if (!bytes.value) return ''
    if (bytes.value < 1_000_000) return `${n(Math.max(1, Math.round(bytes.value / 1000)))} kB`
    return `${n(Math.round(bytes.value / 100_000) / 10)} MB`
  })
  return { pixels, format, size }
}
