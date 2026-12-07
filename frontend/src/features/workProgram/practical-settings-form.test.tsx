import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

const mutateAsync = vi.fn().mockResolvedValue({ practical_components: [], updated_at: null })
const settingsData = {
  practical_components: ['practice', 'lab'] as const,
  updated_at: null,
}

vi.mock('@/entities/workProgram/hooks', () => ({
  usePracticalSettingsQuery: () => ({
    data: settingsData,
    isPending: false,
  }),
  useUpdatePracticalSettingsMutation: () => ({
    mutateAsync,
    isPending: false,
  }),
}))
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

import { PracticalSettingsForm } from '@/features/workProgram/practical-settings-form'

describe('PracticalSettingsForm', () => {
  it('показывает состав практической подготовки и сохраняет изменения', async () => {
    render(<PracticalSettingsForm />)

    const practice = screen.getByLabelText('Практические занятия')
    expect(practice).toBeChecked()

    fireEvent.click(screen.getByLabelText('Теоретическое обучение'))
    fireEvent.click(screen.getByRole('button', { name: /Сохранить настройки/ }))

    await waitFor(() => {
      expect(mutateAsync).toHaveBeenCalledWith(['practice', 'lab', 'theory'])
    })
  })
})
