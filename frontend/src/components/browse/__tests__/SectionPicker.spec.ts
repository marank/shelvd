import { describe, expect, it, vi } from 'vitest'
import { openMenu, renderComponent, settle } from '@/test/utils'
import SectionPicker from '../SectionPicker.vue'

const fields = { fields: [['platform.name'], ['game.genres']], label: () => 'Platform' }

describe('section picker', () => {
  it('picks a field', async () => {
    const update = vi.fn<(value: string) => void>()
    await renderComponent(SectionPicker, {
      props: { ...fields, modelValue: '', 'onUpdate:modelValue': update },
    })
    expect(document.body.textContent).toContain('Sections')
    await openMenu('section-picker')
    ;(document.querySelector('[data-testid="section-platform.name"]') as HTMLElement).click()
    await settle()
    expect(update).toHaveBeenCalledWith('platform.name')
  })

  it('shows the field and clears it again', async () => {
    const update = vi.fn<(value: string) => void>()
    await renderComponent(SectionPicker, {
      props: { ...fields, modelValue: 'platform.name', 'onUpdate:modelValue': update },
    })
    expect(document.querySelector('[data-testid="section-picker"]')?.textContent).toContain(
      'Platform',
    )
    await openMenu('section-picker')
    ;(document.querySelector('[data-testid="section-none"]') as HTMLElement).click()
    await settle()
    expect(update).toHaveBeenCalledWith('')
  })
})
