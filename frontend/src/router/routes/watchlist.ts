import type { RouteRecordRaw } from 'vue-router'

export default [
  {
    path: '/wishlist',
    name: 'wishlist',
    component: () => import('@/features/watchlist/views/WishlistView.vue'),
  },
  // Its address before it was a wishlist.
  { path: '/upcoming', redirect: { name: 'wishlist' } },
  {
    path: '/watchlist/new',
    name: 'tracking-new',
    component: () => import('@/features/watchlist/views/WatchlistEditView.vue'),
  },
  {
    path: '/watchlist/:trackingId/edit',
    name: 'tracking-edit',
    component: () => import('@/features/watchlist/views/WatchlistEditView.vue'),
  },
  {
    path: '/watchlist/:trackingId/take-over',
    name: 'take-over',
    component: () => import('@/features/watchlist/views/TakeOverView.vue'),
  },
] satisfies RouteRecordRaw[]
