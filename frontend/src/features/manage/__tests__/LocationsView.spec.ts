import { describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'
import { mockApi, openMenu, pageText, renderComponent, settle } from '@/test/utils'
import LocationsView from '../views/LocationsView.vue'
import { $, $$, exists, LIB, library, location } from './fixtures'

vi.mock('vue-sonner', () => ({
  toast: { success: vi.fn<(message: string) => void>(), error: vi.fn<(message: string) => void>() },
}))

const url = `/l/${LIB}/locations`
const places = [
  location({ id: 'room', name: 'Living room', kind: 'room', item_count: 1 }),
  location({
    id: 'shelf',
    name: 'Shelf',
    kind: 'shelf',
    parent_id: 'room',
    path: 'Living room › Shelf',
  }),
  location({
    id: 'box',
    name: 'Box A',
    kind: 'box',
    parent_id: 'shelf',
    item_count: 4,
    path: 'Living room › Shelf › Box A',
  }),
  location({ id: 'attic', name: 'Attic', kind: 'unknown' as never }),
]

function api(role: 'owner' | 'editor' | 'viewer', extra: Record<string, unknown> = {}) {
  return mockApi({
    'GET /api/libraries/:id': library(role),
    'GET /api/libraries/:id/locations': places,
    ...extra,
  })
}

const row = (id: string) => $(`[data-item-id="${id}"]`)
const names = () => $$('[data-item-id]').map((r) => r.attributes('data-item-id'))
const menuOf = async (id: string) => openMenu('entry-menu', names().indexOf(id))
const find = async (text: string) => {
  await $('[data-testid=browse-find]').setValue(text)
  await settle()
}

describe('LocationsView', () => {
  it('shows a tree that folds, and leads to what is there', async () => {
    api('viewer')
    await renderComponent(LocationsView, { url })
    await vi.waitFor(() => expect(names()).toEqual(['attic', 'room', 'shelf', 'box']))
    // What is in the places inside counts too, beside what is right there.
    expect(row('room').text()).toContain('1 item · 5 with contents')
    expect(row('box').text()).toContain('4 items')
    expect(row('box').text()).not.toContain('with contents')
    expect(exists('[data-testid=location-new]')).toBe(false)
    expect(exists('[data-testid=entry-menu]')).toBe(false)

    // Each with everything inside it.
    expect(row('room').attributes('href')).toBe(`/l/${LIB}?g=location.room&p=room`)
    expect(row('shelf').attributes('href')).toBe(`/l/${LIB}?g=location.shelf&p=shelf`)
    expect(row('box').attributes('href')).toBe(`/l/${LIB}?g=location.box&p=box`)

    const toggle = () => $('[data-section=room] [data-testid=tree-toggle]')
    await toggle().trigger('click')
    await vi.waitFor(() => expect(names()).toEqual(['attic', 'room']))
    expect(toggle().attributes('aria-expanded')).toBe('false')
    // A search shows what it finds and where that is, folded in or not.
    await find('box a')
    expect(names()).toEqual(['room', 'shelf', 'box'])
    expect($('[data-testid=browse-count]').text()).toBe('1')
    await find('nothing like it')
    expect(pageText()).toContain('Nothing found.')
    await find('')
    expect(names()).toEqual(['attic', 'room'])
  })

  it('folds everything in and out, and sorts each level by itself', async () => {
    api('viewer', {
      'GET /api/libraries/:id/locations': [
        ...places,
        location({ id: 'box10', name: 'Box 10', kind: 'box', parent_id: 'attic' }),
        location({ id: 'box9', name: 'Box 9', kind: 'box', parent_id: 'attic' }),
      ],
    })
    await renderComponent(LocationsView, { url })
    const all = ['attic', 'box9', 'box10', 'room', 'shelf', 'box']
    await vi.waitFor(() => expect(names()).toEqual(all))
    await $('[data-testid=toggle-all]').trigger('click')
    await vi.waitFor(() => expect(names()).toEqual(['attic', 'room']))
    await $('[data-testid=toggle-all]').trigger('click')
    await vi.waitFor(() => expect(names()).toEqual(all))
    await openMenu('sort-button')
    await $('[data-testid=sort-desc]').trigger('click')
    await settle()
    expect(names()).toEqual(['room', 'shelf', 'box', 'attic', 'box10', 'box9'])
  })

  it('shows a list by where they are, and a table', async () => {
    api('viewer')
    await renderComponent(LocationsView, { url })
    await vi.waitFor(() => expect(names()).toHaveLength(4))
    await $('[data-testid=layout-list]').trigger('click')
    await settle()
    const heads = () => $$('[data-testid=section-header] span:first-of-type').map((h) => h.text())
    expect(heads()).toEqual(['Top level', 'Living room', 'Living room › Shelf'])
    await openMenu('section-picker')
    await $('[data-testid=section-kind]').trigger('click')
    await settle()
    expect(heads().slice(-3)).toEqual(['Room', 'Shelf', 'Box'])
    await $('[data-testid=layout-table]').trigger('click')
    await settle()
    expect(exists('[data-testid=column-total]')).toBe(true)
    // The tree is split up by itself.
    await $('[data-testid=layout-tree]').trigger('click')
    await settle()
    expect(exists('[data-testid=section-picker]')).toBe(false)
  })

  it('shows an empty state', async () => {
    mockApi({ 'GET /api/libraries/:id': library('owner'), 'GET /api/libraries/:id/locations': [] })
    await renderComponent(LocationsView, { url })
    await vi.waitFor(() => expect(exists('[data-testid=locations-empty]')).toBe(true))
  })

  it('shows load errors', async () => {
    mockApi({
      'GET /api/libraries/:id': library('owner'),
      'GET /api/libraries/:id/locations': { status: 500, body: { detail: 'Boom.' } },
    })
    await renderComponent(LocationsView, { url })
    await vi.waitFor(() => expect(pageText()).toContain('Boom.'))
  })

  it('leads to the pages for editing and for a new place inside', async () => {
    api('editor')
    await renderComponent(LocationsView, { url })
    await vi.waitFor(() => expect(names()).toHaveLength(4))
    expect($('[data-testid=location-new]').attributes('href')).toBe(`/l/${LIB}/locations/new`)
    await menuOf('shelf')
    expect($('[data-testid=location-add-child]').attributes('href')).toBe(
      `/l/${LIB}/locations/new?parent=shelf`,
    )
    expect($('[data-testid=location-edit]').attributes('href')).toBe(
      `/l/${LIB}/locations/shelf/edit`,
    )
  })

  it('deletes a place after explaining what happens', async () => {
    let fail = true
    const calls = api('owner', {
      'DELETE /api/libraries/:id/locations/:loc': () =>
        fail ? { status: 404, body: { detail: 'Not found.' } } : { status: 204 },
    })
    await renderComponent(LocationsView, { url })
    await vi.waitFor(() => expect(names()).toHaveLength(4))
    await menuOf('room')
    await $('[data-testid=location-delete]').trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=confirm-dialog]')).toBe(true))
    expect(pageText()).toContain('Delete Living room?')
    expect(pageText()).toContain('All places inside it are deleted too')
    await $('[data-testid=confirm-button]').trigger('click')
    await vi.waitFor(() => expect($('[data-testid=confirm-error]').text()).toBe('Not found.'))
    fail = false
    await $('[data-testid=confirm-button]').trigger('click')
    await vi.waitFor(() => expect(exists('[data-testid=confirm-dialog]')).toBe(false))
    expect(calls.filter((c) => c.method === 'DELETE').at(-1)?.path).toBe(
      `/api/libraries/${LIB}/locations/room`,
    )
    expect(toast.success).toHaveBeenCalledWith('Living room deleted.')
  })
})
