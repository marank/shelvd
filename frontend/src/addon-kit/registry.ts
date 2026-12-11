/**
 * The shared modules of a packaged add-on (shared.ts), put where its compiled code reads
 * them. Loaded only when a server has such an add-on, so none of this is part of the first
 * start.
 */
import * as query from '@tanstack/vue-query'
import * as pinia from 'pinia'
// prettier-ignore
import {
  camelize, capitalize, cloneVNode, Comment, computed, createBlock, createCommentVNode,
  createElementBlock, createElementVNode, createSlots, createStaticVNode,
  createTextVNode, createVNode, customRef, defineAsyncComponent, defineComponent, effectScope,
  Fragment, getCurrentInstance, getCurrentScope, guardReactiveProps, h, hasInjectionContext,
  inject, isMemoSame, isProxy, isReactive, isReadonly, isRef, isVNode, markRaw,
  mergeProps, nextTick, normalizeClass, normalizeProps, normalizeStyle, onActivated,
  onBeforeMount, onBeforeUnmount, onBeforeUpdate, onDeactivated, onErrorCaptured, onMounted,
  onScopeDispose, onUnmounted, onUpdated, onWatcherCleanup, openBlock, popScopeId, provide,
  pushScopeId, reactive, readonly, ref, renderList, renderSlot, resolveComponent,
  resolveDirective, resolveDynamicComponent, setBlockTracking, shallowReactive,
  shallowReadonly, shallowRef, Static, Teleport, Text, toDisplayString, toHandlerKey,
  toHandlers, toRaw, toRef, toRefs, toValue, triggerRef, unref, useAttrs, useCssVars, useId,
  useModel, useSlots, useTemplateRef, vModelCheckbox, vModelDynamic, vModelRadio, vModelSelect,
  vModelText, vShow, watch, watchEffect, watchPostEffect, watchSyncEffect,
  withCtx, withDefaults, withDirectives, withKeys, withMemo, withModifiers,
} from 'vue'
// What `<script setup>` compiles to for top-level await, defineModel and rest props.
// prettier-ignore
// @ts-expect-error -- exported by vue for compiled components, left out of its types
import { createPropsRestProxy, mergeModels, withAsyncContext } from 'vue'
import * as i18n from 'vue-i18n'
import * as router from 'vue-router'
import * as sonner from 'vue-sonner'
import * as kit from './index'
import { REGISTRY, type SharedModule } from './shared'

/** The part of vue that is shared (VUE_EXPORTS in shared.ts; a test keeps them equal). */
// prettier-ignore
const vue = {
  camelize, capitalize, cloneVNode, Comment, computed, createBlock, createCommentVNode,
  createElementBlock, createElementVNode, createPropsRestProxy, createSlots, createStaticVNode,
  createTextVNode, createVNode, customRef, defineAsyncComponent, defineComponent, effectScope,
  Fragment, getCurrentInstance, getCurrentScope, guardReactiveProps, h, hasInjectionContext,
  inject, isMemoSame, isProxy, isReactive, isReadonly, isRef, isVNode, markRaw, mergeModels,
  mergeProps, nextTick, normalizeClass, normalizeProps, normalizeStyle, onActivated,
  onBeforeMount, onBeforeUnmount, onBeforeUpdate, onDeactivated, onErrorCaptured, onMounted,
  onScopeDispose, onUnmounted, onUpdated, onWatcherCleanup, openBlock, popScopeId, provide,
  pushScopeId, reactive, readonly, ref, renderList, renderSlot, resolveComponent,
  resolveDirective, resolveDynamicComponent, setBlockTracking, shallowReactive,
  shallowReadonly, shallowRef, Static, Teleport, Text, toDisplayString, toHandlerKey,
  toHandlers, toRaw, toRef, toRefs, toValue, triggerRef, unref, useAttrs, useCssVars, useId,
  useModel, useSlots, useTemplateRef, vModelCheckbox, vModelDynamic, vModelRadio, vModelSelect,
  vModelText, vShow, watch, watchEffect, watchPostEffect, watchSyncEffect, withAsyncContext,
  withCtx, withDefaults, withDirectives, withKeys, withMemo, withModifiers,
}

export const shared: Record<SharedModule, object> = {
  vue,
  'vue-router': router,
  'vue-i18n': i18n,
  pinia,
  '@tanstack/vue-query': query,
  'vue-sonner': sonner,
  '@shelvd/addon-kit': kit,
}

export function installRegistry(): void {
  ;(globalThis as Record<string, unknown>)[REGISTRY] = shared
}
