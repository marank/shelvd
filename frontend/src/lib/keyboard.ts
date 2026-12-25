/**
 * What the on-screen keyboard does in a field. Phones capitalise the first letter and correct
 * words unless a field says otherwise – wrong for anything that isn't prose. Bind one of these
 * to the field: `<Input v-bind="keyboard.name" />`.
 */
const plain = { autocorrect: 'off', spellcheck: false } as const

export const keyboard = {
  /** Typed exactly as it is: user names, keys, colour values. */
  exact: { ...plain, autocapitalize: 'none' },
  /** Codes in capitals: barcodes, article numbers, country codes. */
  code: { ...plain, autocapitalize: 'characters' },
  /** Proper names and titles: capitals as usual, but no word is "corrected". */
  name: plain,
  /** Search and filter fields. */
  search: { ...plain, autocapitalize: 'none' },
} as const
