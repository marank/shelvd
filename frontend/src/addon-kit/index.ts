/**
 * The add-on kit: everything of shelvd an add-on's frontend may use, imported as
 * `@shelvd/addon-kit`. It is a public interface – packaged add-ons are built against it
 * and run with whatever version the server's image has (docs/concept-addons.md). Add to it
 * deliberately, like a new seam; removing or changing an export raises KIT_VERSION.
 */
export { KIT_VERSION } from './shared'

// The seams (src/addons/index.ts)
export type { Addon, AddonFigure, AddonLink, FigureTarget } from '@/addons'

// UI components (shadcn-vue, src/components/ui): those the app uses itself
export * from '@/components/ui/alert'
export * from '@/components/ui/badge'
export * from '@/components/ui/button'
export * from '@/components/ui/card'
export * from '@/components/ui/checkbox'
export * from '@/components/ui/collapsible'
export * from '@/components/ui/dialog'
export * from '@/components/ui/dropdown-menu'
export * from '@/components/ui/empty'
export * from '@/components/ui/input'
export * from '@/components/ui/kbd'
export * from '@/components/ui/label'
export * from '@/components/ui/select'
export * from '@/components/ui/separator'
export * from '@/components/ui/sheet'
export * from '@/components/ui/sidebar'
export * from '@/components/ui/skeleton'
export * from '@/components/ui/sonner'
export * from '@/components/ui/spinner'
export * from '@/components/ui/switch'
export * from '@/components/ui/table'
export * from '@/components/ui/tabs'
export * from '@/components/ui/textarea'
export * from '@/components/ui/toggle'
export * from '@/components/ui/toggle-group'
export * from '@/components/ui/tooltip'

// App components
export { default as ConfirmDialog } from '@/components/app/ConfirmDialog.vue'
export { default as CoverImage } from '@/components/app/CoverImage.vue'
export { default as EditPage } from '@/components/app/EditPage.vue'
export { default as EditSection } from '@/components/app/EditSection.vue'
export { default as PlatformBadge } from '@/components/app/PlatformBadge.vue'
export { default as SuggestionList } from '@/features/works/components/SuggestionList.vue'

// API: the typed client, what an add-on's own client needs, errors and types
export { api, csrfMiddleware, unauthorizedMiddleware } from '@/api/client'
export { ApiError, unwrap } from '@/api/errors'
export type * from '@/api/types'

// State and data
export { useAuthStore } from '@/stores/auth'
export { keys as queryKeys } from '@/features/library/composables/queryKeys'
export { canEdit, useLibraries, useLibrary } from '@/features/library/composables/useLibraries'
export { useWorkSearch } from '@/features/works/composables/useMerge'
export { useListbox } from '@/features/works/composables/useTerms'

// Helpers
export { cn, firstText } from '@/lib/utils'
