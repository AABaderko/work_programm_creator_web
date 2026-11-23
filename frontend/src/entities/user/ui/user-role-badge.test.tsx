import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { UserRoleBadge } from '@/entities/user/ui/user-role-badge'
import type { Role } from '@/entities/role/types'

const role: Role = {
  id: 'role-1',
  code: 'admin',
  name: 'Администратор',
  description: null,
  permissions: [],
  is_system: true,
}

describe('UserRoleBadge', () => {
  it('shows human readable role name', () => {
    render(<UserRoleBadge role={role} />)
    expect(screen.getByText('Администратор')).toBeInTheDocument()
  })

  it('falls back to role name for unknown codes', () => {
    render(<UserRoleBadge role={{ ...role, code: 'custom', name: 'Своя роль' }} />)
    expect(screen.getByText('Своя роль')).toBeInTheDocument()
  })
})
