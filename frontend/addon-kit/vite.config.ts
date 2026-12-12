/**
 * Builds an add-on's frontend for a package (docs/concept-addons.md):
 *
 *   ADDON_SRC=<its frontend folder> ADDON_OUT=<package>/web \
 *     pnpm exec vite build --config addon-kit/vite.config.ts
 *
 * `just addon-package` does that together with the backend part. The source is the same
 * that runs copied into src/addons/<name>/: an index.ts default-exporting an `Addon`,
 * locales/{de,en}.json for its texts. The result is index.js (plus chunks for what it
 * loads later) and style.css with the Tailwind classes it uses, in shelvd's theme.
 *
 * What the add-on shares with the running app (src/addon-kit/shared.ts) is left out of
 * the bundle and read from the app's registry; everything else it imports is bundled.
 */
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { basename, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig, parseAst, type Plugin } from 'vite'

import { REGISTRY, SHARED_EXPORTS, SHARED_MODULES } from '../src/addon-kit/shared.ts'
import { useShared } from './externals.ts'
import {
  markElements,
  scopeAttribute,
  scopeSelector,
  withThemeVariables,
  type SelectorPart,
} from './styles.ts'

function required(name: string): string {
  const value = process.env[name]
  if (!value) throw new Error(`Set ${name} (see addon-kit/vite.config.ts).`)
  return resolve(value)
}

const frontend = fileURLToPath(new URL('..', import.meta.url))
const source = required('ADDON_SRC')
const out = required('ADDON_OUT')
if (!existsSync(join(source, 'index.ts'))) throw new Error(`${source} has no index.ts.`)

// Built from a copy inside the frontend folder, so the add-on's imports of packages
// (icons …) find shelvd's node_modules wherever its repository lives. Tests stay behind.
const work = join(frontend, '.addon-build', basename(source))
rmSync(work, { recursive: true, force: true })
mkdirSync(work, { recursive: true })
cpSync(source, join(work, 'src'), {
  recursive: true,
  filter: (path) => basename(path) !== '__tests__',
})

const locales = ['de', 'en'].filter((l) => existsSync(join(work, 'src', 'locales', `${l}.json`)))
writeFileSync(
  join(work, 'entry.ts'),
  [
    "import './entry.css'",
    "import addon from './src/index.ts'",
    ...locales.map((l) => `import ${l} from './src/locales/${l}.json'`),
    `export default { ...addon, messages: { ${locales.join(', ')} } }`,
    '',
  ].join('\n'),
)
// Only the add-on's own utility classes, in the layers and with the theme of the app's
// stylesheet (which is referenced, not repeated): no reset, no fonts. Every rule is tied
// to the add-on's own elements (styles.ts), so it can't restyle the app.
const scope = scopeAttribute(basename(source))
writeFileSync(
  join(work, 'entry.css'),
  [
    '@layer theme, base, components, utilities;',
    "@reference '../../src/assets/main.css';",
    "@import 'tailwindcss/utilities.css' layer(utilities) source(none);",
    "@source './src';",
    '',
  ].join('\n'),
)
const assets = join(frontend, 'src', 'assets')
const appStyles = ['main.css', 'shadcn-tailwind.css']
  .map((file) => readFileSync(join(assets, file), 'utf8'))
  .join('\n')
const defaultTheme = readFileSync(
  createRequire(import.meta.url).resolve('tailwindcss/theme.css'),
  'utf8',
)

function kitOnly(): Plugin {
  return {
    name: 'shelvd:kit-only',
    enforce: 'pre',
    resolveId(id, importer) {
      if (id.startsWith('@/')) {
        this.error(
          `${importer ?? 'The add-on'} imports "${id}". Add-ons use shelvd through ` +
            '@shelvd/addon-kit only (src/addon-kit/index.ts); add what is missing there.',
        )
      }
    },
  }
}

function sharedModules(): Plugin {
  return {
    name: 'shelvd:shared-modules',
    renderChunk(code) {
      const result = useShared(code, SHARED_MODULES, REGISTRY, parseAst, SHARED_EXPORTS)
      return result === null ? null : { code: result, map: null }
    },
    // On the written file: Vite finishes the stylesheet after every plugin's bundle hooks.
    writeBundle() {
      const styles = join(out, 'style.css')
      if (existsSync(styles)) {
        const css = readFileSync(styles, 'utf8')
        if (css.includes('@layer utilities{') && !css.includes(`[${scope}]`))
          throw new Error('The add-on stylesheet is not scoped to its elements.')
        writeFileSync(styles, withThemeVariables(css, defaultTheme, appStyles))
      }
    },
    closeBundle() {
      rmSync(work, { recursive: true, force: true })
    },
  }
}

export default defineConfig({
  root: frontend,
  publicDir: false,
  plugins: [
    kitOnly(),
    vue({ template: { compilerOptions: { nodeTransforms: [markElements(scope)] } } }),
    tailwindcss(),
    sharedModules(),
  ],
  css: {
    transformer: 'lightningcss',
    lightningcss: {
      visitor: {
        Selector: (selector) => scopeSelector(selector as SelectorPart[], scope) as never,
      },
    },
  },
  // A library build keeps this for the consumer's bundler; here the browser is the consumer.
  define: { 'process.env.NODE_ENV': JSON.stringify('production') },
  build: {
    outDir: out,
    emptyOutDir: true,
    lib: {
      entry: join(work, 'entry.ts'),
      formats: ['es'],
      fileName: () => 'index.js',
      cssFileName: 'style',
    },
    rolldownOptions: {
      external: [...SHARED_MODULES],
      output: {
        chunkFileNames: '[name]-[hash].js',
        // index.js and style.css are what the app asks for; everything else carries a hash.
        assetFileNames: (asset) =>
          asset.names.some((name) => name.endsWith('.css'))
            ? 'style.css'
            : '[name]-[hash][extname]',
      },
    },
  },
})
