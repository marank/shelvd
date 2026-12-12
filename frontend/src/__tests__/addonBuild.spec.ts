import { parseAst } from 'vite'
import { describe, expect, it } from 'vitest'
import { shared } from '@/addon-kit/registry'
import { REGISTRY, SHARED_EXPORTS, SHARED_MODULES, VUE_EXPORTS } from '@/addon-kit/shared'
import { useShared } from '../../addon-kit/externals'
import {
  markElements,
  scopeAttribute,
  scopeSelector,
  withThemeVariables,
  type SelectorPart,
} from '../../addon-kit/styles'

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

  const cls = (name: string) => ({ type: 'class', name })
  const scoped = {
    type: 'pseudo-class',
    kind: 'where',
    selectors: [[{ type: 'attribute', name: 'data-sa-demo' }]],
  }

  it('is tied to the elements of the add-on', () => {
    expect(scopeAttribute('my_addon')).toBe('data-sa-my-addon')
    expect(scopeSelector([cls('hidden')], 'data-sa-demo')).toEqual([cls('hidden'), scoped])
    const last = { type: 'pseudo-class', kind: 'last-child' }
    expect(scopeSelector([cls('last:border-b-0'), last], 'data-sa-demo')).toEqual([
      cls('last:border-b-0'),
      scoped,
      last,
    ])
    // Utilities that style children name their class inside :where().
    const child = { type: 'combinator', value: 'child' }
    const where = (inner: SelectorPart[]) => ({
      type: 'pseudo-class',
      kind: 'where',
      selectors: [inner],
    })
    expect(scopeSelector([where([cls('space-y-4'), child, last])], 'data-sa-demo')).toEqual([
      where([cls('space-y-4'), scoped, child, last]),
    ])
    // Nothing to scope, and never twice.
    const root = [{ type: 'pseudo-class', kind: 'root' }]
    expect(scopeSelector(root, 'data-sa-demo')).toEqual(root)
    const done = [cls('hidden'), scoped]
    expect(scopeSelector(done, 'data-sa-demo')).toBe(done)
  })

  it("marks the elements and components of the add-on's templates", () => {
    const mark = markElements('data-sa-demo')
    const node = (tag: string, tagType: number, type = 1) => ({ type, tag, tagType, props: [] })
    const [div, button, slot, template, teleport, text] = [
      node('div', 0),
      node('Button', 1),
      node('slot', 2),
      node('template', 3),
      node('Teleport', 1),
      node('', 0, 2),
    ]
    for (const each of [div, button, slot, template, teleport, text]) mark(each)
    expect(div.props).toMatchObject([{ type: 6, name: 'data-sa-demo' }])
    expect(button.props).toHaveLength(1)
    expect([slot, template, teleport, text].map((each) => each.props.length)).toEqual([0, 0, 0, 0])
  })
})
