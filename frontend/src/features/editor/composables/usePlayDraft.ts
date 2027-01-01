import { computed, shallowRef, type Ref } from 'vue'
import type { PlayStateIn, Schemas } from '@/api/types'
import { useWorkRating } from '@/features/game/composables/useWorkRating'
import { usePlayStates } from '@/features/game/composables/usePlayStates'

export type PlayDraft = Required<PlayStateIn>
/** The fields that are the person's: of the game on a platform, and of the game. */
export const OWN = ['play_status', 'rating']

/** When and how completely says something only of a finished game. */
const tidy = ({ status, completed, finished_on }: PlayDraft): PlayDraft =>
  status === 'finished'
    ? { status, completed, finished_on }
    : { status, completed: false, finished_on: null }

/** What was changed of the person's own play status (per platform) and rating: neither is
 * a copy's or the catalog's, so it is kept beside the levels' drafts and saved with them. */
export function usePlayDraft(workId: Ref<string>) {
  const { states } = usePlayStates(workId)
  const { rating: saved } = useWorkRating(workId)
  const rated = shallowRef<{ value: number | null }>()
  const edits = shallowRef<Record<string, PlayDraft>>({})

  const entry = (platformId: string) =>
    states.data.value?.find((state) => state.platform.id === platformId)
  const savedState = (platformId: string): PlayDraft => {
    const state = entry(platformId)
    return {
      status: state?.status ?? 'unplayed',
      completed: state?.completed ?? false,
      finished_on: state?.finished_on ?? null,
    }
  }
  const stateOf = (platformId: string) => edits.value[platformId] ?? savedState(platformId)
  function undoState(platformId: string) {
    const { [platformId]: _gone, ...rest } = edits.value
    edits.value = rest
  }
  function setState(platformId: string, patch: Partial<PlayDraft>) {
    const next = tidy({ ...stateOf(platformId), ...patch })
    if (JSON.stringify(next) === JSON.stringify(savedState(platformId))) undoState(platformId)
    else edits.value = { ...edits.value, [platformId]: next }
  }
  const rating = computed<number | null>({
    get: () => (rated.value ? rated.value.value : (saved.data.value ?? null)),
    set: (value) => (rated.value = value === (saved.data.value ?? null) ? undefined : { value }),
  })

  const fields = computed(() => [
    ...(Object.keys(edits.value).length ? ['play_status'] : []),
    ...(rated.value ? ['rating'] : []),
  ])
  const body = computed<Schemas['OwnEdit'] | null>(() =>
    fields.value.length
      ? {
          states: Object.entries(edits.value).map(([platform_id, state]) => ({
            platform_id,
            ...state,
          })),
          ...(rated.value && {
            rating: rated.value.value === null ? null : { rating: rated.value.value },
          }),
        }
      : null,
  )

  return {
    pending: computed(() => states.isPending.value || saved.isPending.value),
    /** Platforms the person said something for. */
    platforms: computed(() => (states.data.value ?? []).map((state) => state.platform)),
    /** Noted from play time, not said by the person. */
    automatic: (platformId: string) =>
      !edits.value[platformId] && entry(platformId)?.manual === false,
    stateOf,
    setState,
    rating,
    fields,
    body,
    /** On this platform, or – without one – on any. */
    changed: (name: string, platformId?: string) =>
      name === 'play_status' && platformId
        ? platformId in edits.value
        : fields.value.includes(name),
    undo(name: string, platformId?: string) {
      if (name === 'rating') rated.value = undefined
      else if (platformId) undoState(platformId)
      else edits.value = {}
    },
    discard() {
      rated.value = undefined
      edits.value = {}
    },
  }
}
