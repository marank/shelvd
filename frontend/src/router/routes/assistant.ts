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
] satisfies RouteRecordRaw[]
