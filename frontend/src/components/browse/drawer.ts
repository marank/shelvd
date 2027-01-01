import { inject, type InjectionKey } from 'vue'

/** The drawer a control sits in on a phone (`BrowseBar`). */
export interface Drawer {
  /** Closes it; `then` runs once it is gone and no longer holds the focus. */
  close: (then?: () => void) => void
}
export const DRAWER: InjectionKey<Drawer> = Symbol('drawer')
/** null = the control stands in the head itself. */
export const useDrawer = () => inject(DRAWER, null)
