import type { RouteRecordRaw } from 'vue-router'

export default [
  {
    path: '/account',
    name: 'account',
    component: () => import('@/features/account/views/AccountView.vue'),
  },
  {
    path: '/users',
    name: 'users',
    meta: { admin: true },
    component: () => import('@/features/account/views/UsersView.vue'),
  },
  {
    path: '/users/new',
    name: 'user-new',
    meta: { admin: true },
    component: () => import('@/features/account/views/UserEditView.vue'),
  },
  {
    path: '/users/:userId',
    name: 'user-edit',
    meta: { admin: true },
    props: true,
    component: () => import('@/features/account/views/UserEditView.vue'),
  },
] satisfies RouteRecordRaw[]
