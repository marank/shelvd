import type { RouteRecordRaw } from 'vue-router'

export default [
  {
    path: '/assistant/access',
    name: 'assistant-access',
    component: () => import('@/features/assistant/views/AccessView.vue'),
  },
  {
    path: '/assistant/access/new',
    name: 'assistant-access-new',
    component: () => import('@/features/assistant/views/AccessTokenNewView.vue'),
  },
  {
    path: '/assistant/changes',
    name: 'assistant-changes',
    component: () => import('@/features/assistant/views/ChangeListView.vue'),
  },
  {
    path: '/assistant/changes/:changeSetId',
    name: 'assistant-change-set',
    props: true,
    component: () => import('@/features/assistant/views/ChangesView.vue'),
  },
  // Where an OAuth client sends the browser (the server's metadata names this address):
  // signed in or sent to the login first, then asked.
  {
    path: '/oauth/authorize',
    name: 'assistant-connect',
    component: () => import('@/features/assistant/views/ConnectView.vue'),
    meta: { layout: 'auth' },
  },
] satisfies RouteRecordRaw[]
