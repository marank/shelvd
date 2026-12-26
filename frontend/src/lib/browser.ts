/** Leaving the app for an address, which loads afresh; an object, so tests can watch it. */
export const browser = { go: (url: string) => window.location.assign(url) }
