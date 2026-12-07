import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { CollegeProfile } from '@/entities/college/types'

const { mutateMock } = vi.hoisted(() => ({ mutateMock: vi.fn() }))

vi.mock('@/entities/college/hooks', () => ({
  useUpdateCollegeProfileMutation: () => ({
    mutateAsync: mutateMock,
    isPending: false,
  }),
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}))

import { CollegeProfileForm } from '@/features/college/college-profile-form'

const profile: CollegeProfile = {
  id: 'college-1',
  ministry_name: 'Министерство образования Кузбасса',
  organization_name: 'Государственное профессиональное образовательное учреждение',
  organization_short_name: 'ГПОУ',
  updated_at: '2026-12-02T00:00:00Z',
}

describe('CollegeProfileForm', () => {
  it('показывает реквизиты и отправляет изменения', async () => {
    mutateMock.mockReset()
    mutateMock.mockResolvedValueOnce(profile)
    render(<CollegeProfileForm profile={profile} canManage />)

    expect(screen.getByLabelText('Министерство')).toHaveValue('Министерство образования Кузбасса')
    expect(screen.getByLabelText('Краткое наименование')).toHaveValue('ГПОУ')

    fireEvent.change(screen.getByLabelText('Краткое наименование'), {
      target: { value: 'ГПОУ Кузбасса' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Сохранить' }))

    await waitFor(() => {
      expect(mutateMock).toHaveBeenCalledWith({
        ministry_name: 'Министерство образования Кузбасса',
        organization_name: 'Государственное профессиональное образовательное учреждение',
        organization_short_name: 'ГПОУ Кузбасса',
      })
    })
  })

  it('не даёт редактировать без прав', () => {
    render(<CollegeProfileForm profile={profile} canManage={false} />)

    expect(screen.getByLabelText('Министерство')).toBeDisabled()
    expect(screen.queryByRole('button', { name: 'Сохранить' })).toBeNull()
  })
})
