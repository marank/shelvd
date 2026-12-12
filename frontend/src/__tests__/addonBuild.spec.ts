import { parseAst } from 'vite'
import { describe, expect, it } from 'vitest'
import { shared } from '@/addon-kit/registry'
import { REGISTRY, SHARED_EXPORTS, SHARED_MODULES, VUE_EXPORTS } from '@/addon-kit/shared'
import { useShared } from '../../addon-kit/externals'
import { overridesApp, withThemeVariables } from '../../addon-kit/styles'

const rewrite = (code: string) =>
  useShared(code, SHARED_MODULES, REGISTRY, parseAst, SHARED_EXPORTS)

describe("a packaged add-on's code", () => {
  it('reads shared modules from the registry instead of importing them', () => {
    const code = [
      'import { ref as r, computed } from "vue";',
      'import * as router from "vue-router";',
      'import kit, { Button } from "@shelvd/addon-kit";',
      'import "pinia";',
      'import { t } from "./chunk-abc.js";',
      'export const x = r(computed, router, kit, Button, t);',
    ].join('\n')
    expect(rewrite(code)).toBe(
      [
        'const { "ref": r, computed } = globalThis.__shelvd_kit__["vue"];',
        'const router = globalThis.__shelvd_kit__["vue-router"];',
        'const { "default": kit, Button } = globalThis.__shelvd_kit__["@shelvd/addon-kit"];',
        '',
        'import { t } from "./chunk-abc.js";',
        'export const x = r(computed, router, kit, Button, t);',
      ].join('\n'),
    )
  })

  it('is left alone when it shares nothing', () => {
    expect(rewrite('import { t } from "./chunk.js"; export default t')).toBeNull()
  })

  it('may use of vue only what the app shares', () => {
    expect(() => rewrite('import { Transition, ref } from "vue"')).toThrow(/without: Transition/)
    expect(() => rewrite('import * as vue from "vue"')).toThrow(/without: \*/)
  })

  it("can't re-export or lazily import a shared module", () => {
    expect(() => rewrite('export { ref } from "vue"')).toThrow(/re-exported/)
    expect(() => rewrite('export * from "pinia"')).toThrow(/re-exported/)
    expect(() => rewrite('const m = import("vue-i18n")')).toThrow(/dynamically/)
    expect(() => rewrite("const m = import('vue-i18n')")).toThrow(/dynamically/)
  })

  it('finds in the app exactly the part of vue the build allows', () => {
    expect(Object.keys(shared.vue).sort()).toEqual([...VUE_EXPORTS].sort())
  })
})

describe("a packaged add-on's stylesheet", () => {
  const theme = [
    '@theme default {',
    '  --color-emerald-600: oklch(59.6% 0.145 163.225);',
    '  --color-red-500: red;',
    '  --spacing: 0.25rem;',
    '  --text-sm: 0.875rem;',
    '  --text-sm--line-height: calc(1.25 / 0.875);',
    '  --font-sans: ui-sans-serif,',
    '    system-ui;',
    '  --default-font-family: --theme(--font-sans, initial);',
    '  --leading-tight: var(--spacing);',
    '}',
  ].join('\n')
  const app = '@theme inline { --font-sans: Geist; --color-primary: var(--primary); }'

  it('gets the default theme variables it uses and the app may not have', () => {
    const css =
      '.a{color:var(--color-emerald-600);font-family:var(--font-sans);line-height:var(--leading-tight)}' +
      '.b{color:var(--primary);margin:var(--tw-x);font-family:var(--default-font-family)}'
    expect(withThemeVariables(css, theme, app)).toBe(
      `${css}\n@layer theme{:root,:host{--color-emerald-600:oklch(59.6% 0.145 163.225);` +
        '--leading-tight:var(--spacing);--spacing:0.25rem}}\n',
    )
  })

  it('stays as it is when nothing is missing', () => {
    const css = '.a{--spacing:1px;margin:var(--spacing);color:var(--primary)}'
    expect(withThemeVariables(css, theme, app)).toBe(css)
  })

  it('must stay below the utilities of the app', () => {
    expect(overridesApp('@layer components{.hidden{display:none}}')).toBe(false)
    expect(overridesApp('/*! x */@layer theme,base,components;@layer theme{:root{--a:1}}')).toBe(
      false,
    )
    expect(overridesApp('@property --x{syntax:"*";inherits:false}')).toBe(false)
    expect(overridesApp('@layer components{.a{b:c}}@layer utilities{.hidden{display:none}}')).toBe(
      true,
    )
    expect(overridesApp('@layer components{.a{b:c}}.hidden{display:none}')).toBe(true)
  })
})
