import { describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'
import { mockApi, openMenu, pageText, renderComponent, settle } from '@/test/utils'
import { todayIso } from '../composables/format'
import LoansView from '../views/LoansView.vue'
import { $, $$, exists, LIB, library, loan } from './fixtures'

vi.mock('vue-sonner', () => ({
  toast: { success: vi.fn<(message: string) => void>(), error: vi.fn<(message: string) => void>() },
}))

const url = `/l/${LIB}/loans`
const open = [
  loan({ id: 'l1', item_title: 'Mario Kart 8', overdue: true }),
  loan({ id: 'l2', item_id: 'item-2', item_title: 'Zelda', due_on: null, platform: 'NDS' }),
]
const returned = [loan({ id: 'l3', item_title: 'Metroid', returned_on: '2026-10-20' })]

function api(role: 'owner' | 'editor' | 'viewer', extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/libraries/:id': library(role),
    'GET /api/catalog/platforms': [
      {
        id: 'x',
        name: 'Nintendo Switch',
        short_name: 'Switch',
        slug: 'switch',
        manufacturer: 'Nintendo',
        media_type: 'cartridge',
        release_year: 2017,
      },
    ],
    'GET /api/libraries/:id/loans': ({ query }: { query: URLSearchParams }) =>
      query.get('open') === 'true' ? open : returned,
    ...extra,
  })
}

const rows = () => $$('[data-testid=item-row]')
const sections = () =>
  $$('[data-testid=item-section]').map(
    (s) => `${s.element.dataset.section}: ${s.findAll('[data-item-id]').length}`,
  )
const menu = (index: number) => openMenu('entry-menu', index)

describe('LoansView', () => {
  it('lists loans by where they stand, sums them up and leads to the copy', async () => {
    api('viewer')
    const { router } = await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect(rows()).toHaveLength(3))
    expect(sections()).toEqual(['overdue: 1', 'open: 1', 'returned: 1'])
    expect($('[data-testid=status-bar]').text()).toBe('2 open · 1 overdue')
    // the section says it is overdue
    expect(rows()[0]!.text()).not.toContain('Overdue')
    expect(rows()[0]!.text()).toMatch(/until Oct 15, 2026 · Carol · since Oct 1, 2026/)
    expect(rows()[1]!.text()).not.toContain('until')
    expect(rows()[2]!.text()).toContain('back on Oct 20, 2026')
    // viewers can't change anything
    expect(exists('[data-testid=loan-return]')).toBe(false)
    expect(exists('[data-testid=entry-menu]')).toBe(false)

    await rows()[1]!.trigger('click')
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/items/item-2'))
  })

  it('shows them as a table and by who has them', async () => {
    api('owner')
    await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect(rows()).toHaveLength(3))
    await $('[data-testid=layout-table]').trigger('click')
    await settle()
    const late = $('[data-item-id=l1]')
    expect(late.text()).toContain('Carol')
    expect(late.find('.text-destructive').text()).toBe('Oct 15, 2026')
    expect($('[data-item-id=l2]').text()).toContain('—')

    await openMenu('section-picker')
    await $('[data-testid=section-borrower]').trigger('click')
    await settle()
    expect(sections()).toEqual(['p1: 3'])
    await $('[data-testid=layout-list]').trigger('click')
    await settle()
    expect($('[data-item-id=l1]').text()).toContain('Overdue')
    await $('[data-testid=layout-table]').trigger('click')
    await settle()

    // The newest come first as it is, so a tap on that column turns it round.
    const lent = () => $('[data-testid=column-lent]').attributes('aria-sort')
    expect(lent()).toBe('descending')
    await $('[data-testid=sort-by-lent]').trigger('click')
    await vi.waitFor(() => expect(lent()).toBe('ascending'))
    await $('[data-testid=sort-by-lent]').trigger('click')
    await vi.waitFor(() => expect(lent()).toBe('descending'))
  })

  it('offers returning in the menu of a tile', async () => {
    api('owner')
    await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect(rows()).toHaveLength(3))
    await $('[data-testid=layout-grid]').trigger('click')
    await settle()
    expect(exists('[data-testid=loan-return]')).toBe(false)
    await menu(0)
    await $('[data-testid=loan-return]').trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=return-date]')).toBe(true))
  })

  it('has an empty state', async () => {
    mockApi({
      'GET /api/libraries/:id': library('owner'),
      'GET /api/libraries/:id/loans': [],
    })
    await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect(exists('[data-testid=loans-empty]')).toBe(true))
    expect(pageText()).toContain('Nothing is lent out right now.')
  })

  it('shows load errors', async () => {
    mockApi({
      'GET /api/libraries/:id': library('owner'),
      'GET /api/libraries/:id/loans': { status: 403, body: { detail: 'No access.' } },
    })
    await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect(pageText()).toContain('No access.'))
  })

  it('lets editors mark a loan returned with a date', async () => {
    const calls = api('editor', {
      'POST /api/libraries/:id/loans/:loan/return': loan({ id: 'l1', returned_on: '2026-10-30' }),
    })
    const { router } = await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect($$('[data-testid=loan-return]')).toHaveLength(2))
    await $$('[data-testid=loan-return]')[0]!.trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=return-date]')).toBe(true))
    expect(($('[data-testid=return-date]').element as HTMLInputElement).value).toBe(todayIso())
    await $('[data-testid=return-date]').setValue('2026-10-30')
    await $('[data-testid=confirm-button]').trigger('click')
    await vi.waitFor(() =>
      expect(calls.find((c) => c.method === 'POST')?.body).toEqual({ returned_on: '2026-10-30' }),
    )
    expect(calls.find((c) => c.method === 'POST')?.path).toBe(
      `/api/libraries/${LIB}/loans/l1/return`,
    )
    await vi.waitFor(() => expect(exists('[data-testid=confirm-dialog]')).toBe(false))
    expect(toast.success).toHaveBeenCalled()
    // the click on the action did not open the item
    expect(router.currentRoute.value.name).toBe('loans')
    // loans were refetched
    expect(
      calls.filter((c) => c.path.endsWith('/loans') && c.method === 'GET').length,
    ).toBeGreaterThan(2)
  })

  it('shows the error when returning fails and can cancel', async () => {
    const calls = api('owner', {
      'POST /api/libraries/:id/loans/:loan/return': {
        status: 400,
        body: { detail: 'Date before lending.' },
      },
    })
    await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect($$('[data-testid=loan-return]')).toHaveLength(2))
    await $$('[data-testid=loan-return]')[0]!.trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=return-date]')).toBe(true))
    await $('[data-testid=confirm-button]').trigger('click')
    // the dialog stays open to correct the date
    await vi.waitFor(() =>
      expect($('[data-testid=confirm-error]').text()).toBe('Date before lending.'),
    )
    const cancel = $$('[data-testid=confirm-dialog] button').find((b) => b.text() === 'Cancel')!
    await cancel.trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=confirm-dialog]')).toBe(false))

    // an emptied date field lets the server use today
    await $$('[data-testid=loan-return]')[1]!.trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=return-date]')).toBe(true))
    expect(exists('[data-testid=confirm-error]')).toBe(false)
    await $('[data-testid=return-date]').setValue('')
    await $('[data-testid=confirm-button]').trigger('click')
    await vi.waitFor(() =>
      expect(calls.filter((c) => c.method === 'POST').at(-1)?.body).toEqual({ returned_on: null }),
    )
  })

  it('deletes a loan entry after confirmation and shows errors', async () => {
    let fail = true
    const calls = api('owner', {
      'DELETE /api/libraries/:id/loans/:loan': () =>
        fail ? { status: 409, body: { detail: 'Locked.' } } : { status: 204 },
    })
    await renderComponent(LoansView, { url })
    await vi.waitFor(() => expect($$('[data-testid=entry-menu]')).toHaveLength(3))
    await menu(1)
    await $('[data-testid=loan-delete]').trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=confirm-dialog]')).toBe(true))
    expect(pageText()).toContain('The entry for Zelda disappears')
    await $('[data-testid=confirm-button]').trigger('click')
    await vi.waitFor(() => expect($('[data-testid=confirm-error]').text()).toBe('Locked.'))
    fail = false
    await $('[data-testid=confirm-button]').trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=confirm-dialog]')).toBe(false))
    expect(calls.filter((c) => c.method === 'DELETE').map((c) => c.path)).toEqual([
      `/api/libraries/${LIB}/loans/l2`,
      `/api/libraries/${LIB}/loans/l2`,
    ])
    await settle()
  })
})
