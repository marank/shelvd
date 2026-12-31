import type { GroupField } from '@/api/types'

/** The library's copies of one group: those at a place, of an owner … */
export const groupItems = (libraryId: string, field: GroupField, key: string) => ({
  name: 'explorer',
  params: { libraryId },
  query: { g: field, p: key },
})
