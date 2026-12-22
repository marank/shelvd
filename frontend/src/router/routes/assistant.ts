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
] satisfies RouteRecordRaw[]
