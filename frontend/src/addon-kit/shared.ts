/**
 * What a packaged add-on shares with the app instead of bundling its own copy. Read by the
 * app (registry.ts) and by the add-on build (frontend/addon-kit/vite.config.ts), so both
 * sides always agree. No imports here: the build reads this file in Node.
 */

/** Major version of the add-on kit. Raise it when something in src/addon-kit/index.ts is
 * removed or changes its meaning (additions don't count); packages built for another
 * version are left out. */
export const KIT_VERSION = 1

/** The modules a packaged add-on takes from the running app: libraries that only work as
 * one instance, and the kit itself. */
export const SHARED_MODULES = [
  'vue',
  'vue-router',
  'vue-i18n',
  'pinia',
  '@tanstack/vue-query',
  'vue-sonner',
  '@shelvd/addon-kit',
] as const

export type SharedModule = (typeof SHARED_MODULES)[number]

/**
 * Of `vue` only these are shared: what compiled templates call and the composition API.
 * Sharing all of it would put the parts the app never uses (transitions, server rendering …)
 * into everybody's first start. An add-on that imports another name fails to build; adding
 * one here is an addition to the kit.
 */
// prettier-ignore
export const VUE_EXPORTS = [
  'camelize', 'capitalize', 'cloneVNode', 'Comment', 'computed', 'createBlock',
  'createCommentVNode', 'createElementBlock', 'createElementVNode', 'createPropsRestProxy',
  'createSlots', 'createStaticVNode', 'createTextVNode', 'createVNode', 'customRef',
  'defineAsyncComponent', 'defineComponent', 'effectScope', 'Fragment', 'getCurrentInstance',
  'getCurrentScope', 'guardReactiveProps', 'h', 'hasInjectionContext', 'inject', 'isMemoSame',
  'isProxy', 'isReactive', 'isReadonly', 'isRef', 'isVNode', 'markRaw', 'mergeModels',
  'mergeProps', 'nextTick', 'normalizeClass', 'normalizeProps', 'normalizeStyle',
  'onActivated', 'onBeforeMount', 'onBeforeUnmount', 'onBeforeUpdate', 'onDeactivated',
  'onErrorCaptured', 'onMounted', 'onScopeDispose', 'onUnmounted', 'onUpdated',
  'onWatcherCleanup', 'openBlock', 'popScopeId', 'provide', 'pushScopeId', 'reactive',
  'readonly', 'ref', 'renderList', 'renderSlot', 'resolveComponent', 'resolveDirective',
  'resolveDynamicComponent', 'setBlockTracking', 'shallowReactive', 'shallowReadonly',
  'shallowRef', 'Static', 'Teleport', 'Text', 'toDisplayString', 'toHandlerKey', 'toHandlers',
  'toRaw', 'toRef', 'toRefs', 'toValue', 'triggerRef', 'unref', 'useAttrs', 'useCssVars',
  'useId', 'useModel', 'useSlots', 'useTemplateRef', 'vModelCheckbox', 'vModelDynamic',
  'vModelRadio', 'vModelSelect', 'vModelText', 'vShow', 'watch', 'watchEffect',
  'watchPostEffect', 'watchSyncEffect', 'withAsyncContext', 'withCtx', 'withDefaults',
  'withDirectives', 'withKeys', 'withMemo', 'withModifiers',
] as const

/** Modules shared only in part, with the names that are. */
export const SHARED_EXPORTS: Partial<Record<SharedModule, readonly string[]>> = {
  vue: VUE_EXPORTS,
}

/** Where the app puts them (on globalThis) before it imports an add-on. */
export const REGISTRY = '__shelvd_kit__'
