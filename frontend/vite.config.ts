import { fileURLToPath, URL } from 'node:url'

import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'
import tailwindcss from '@tailwindcss/vite'
import basicSsl from '@vitejs/plugin-basic-ssl'

// The repo's .env (shared with Django, see .env.example); real env vars win. Read here
// rather than in a config callback because vitest.config.ts merges this object.
const env = loadEnv(
  process.env.NODE_ENV ?? 'development',
  fileURLToPath(new URL('..', import.meta.url)),
  '',
)
const backend = env.VITE_BACKEND_URL || `http://127.0.0.1:${env.BACKEND_PORT || '8000'}`
// DEV_HTTPS=true: self-signed https, so phones in the LAN may use the camera (scanner).
const https = env.DEV_HTTPS === 'true'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue(), vueDevTools(), tailwindcss(), ...(https ? [basicSsl()] : [])],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      // What add-ons import shelvd through; a packaged add-on gets it from the running app
      // instead (addon-kit/vite.config.ts).
      '@shelvd/addon-kit': fileURLToPath(new URL('./src/addon-kit/index.ts', import.meta.url)),
    },
  },
  build: {
    rolldownOptions: {
      // The kit only passes things on. Told so, the bundler gives an add-on that is copied
      // into src/addons just what it imports, instead of the whole kit at the first start.
      treeshake: {
        moduleSideEffects: [{ test: /\/src\/addon-kit\/index\.ts$/, sideEffects: false }],
      },
    },
  },
  server: {
    // Same port as the Docker stack (APP_PORT); backend/config/settings.py allows it for
    // CSRF in DEBUG.
    port: Number(env.APP_PORT || '8080'),
    strictPort: true,
    // Same origin as in Docker: Django must see the browser's Host for CSRF, so no
    // changeOrigin.
    proxy: {
      '/api': { target: backend },
      // The documents OAuth clients read first; in Docker nginx passes them on.
      '/.well-known/oauth-': { target: backend },
      '/admin': { target: backend },
      '/django-static': { target: backend },
      '/media': { target: backend },
    },
  },
})
