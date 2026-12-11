import type { RouteRecordRaw } from 'vue-router'

export default [
  { path: '/hello', name: 'hello', component: () => import('./views/HelloView.vue') },
] satisfies RouteRecordRaw[]
