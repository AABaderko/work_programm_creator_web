import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

const { mutateMock } = vi.hoisted(() => ({ mutateMock: vi.fn() }))

vi.mock('@/entities/user/hooks', () => ({
  useChangePasswordMutation: () => ({
    mutateAsync: mutateMock,
    isPending: false,
  }),
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}))

import { ChangePasswordDialog } from '@/features/auth/change-password-dialog'

const openDialog = (): void => {
  render(<ChangePasswordDialog open onOpenChange={vi.fn()} />)
}

const fillForm = (confirm = 'new-secure-pass-456'): void => {
  fireEvent.change(screen.getByLabelText('Текущий пароль'), {
    target: { value: 'current-pass-123' },
  })
  fireEvent.change(screen.getByLabelText('Новый пароль'), {
    target: { value: 'new-secure-pass-456' },
  })
  fireEvent.change(screen.getByLabelText('Повторите новый пароль'), {
    target: { value: confirm },
  })
}

describe('ChangePasswordDialog', () => {
  it('отправляет текущий и новый пароль', async () => {
    mutateMock.mockReset()
    mutateMock.mockResolvedValueOnce(undefined)
    openDialog()
    fillForm()

    fireEvent.click(screen.getByRole('button', { name: 'Сменить пароль' }))

    await waitFor(() => {
      expect(mutateMock).toHaveBeenCalledWith({
        current_password: 'current-pass-123',
        new_password: 'new-secure-pass-456',
      })
    })
  })

  it('показывает ошибку при несовпадении паролей', async () => {
    mutateMock.mockReset()
    openDialog()
    fillForm('other-pass-789')

    fireEvent.click(screen.getByRole('button', { name: 'Сменить пароль' }))

    expect(await screen.findByText('Пароли не совпадают')).toBeInTheDocument()
    expect(mutateMock).not.toHaveBeenCalled()
  })
})
