import { describe, expect, it } from 'vitest'
import { can } from '@/entities/user/lib/permissions'
import type { User } from '@/entities/user/types'

const role = {
  id: 'role-1',
  code: 'manager',
  name: 'Менеджер',
  description: null,
  permissions: ['users:read'],
  is_system: true,
}

const user: User = {
  id: 'user-1',
  login: 'manager',
  email: 'manager@example.com',
  last_name: 'Максимов',
  first_name: 'Максим',
  patronymic: 'Максимович',
  full_name: 'Максимов Максим Максимович',
  short_name: 'Максимов М.М.',
  doc_name: 'М.М. Максимов',
  is_active: true,
  is_superuser: false,
  is_verified: true,
  role,
  position: null,
  cmk: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

describe('can', () => {
  it('allows permission present in the role', () => {
    expect(can(user, 'users:read')).toBe(true)
  })

  it('denies permission missing in the role', () => {
    expect(can(user, 'users:delete')).toBe(false)
  })

  it('allows everything for superuser, denies for anonymous', () => {
    expect(can({ ...user, is_superuser: true }, 'users:delete')).toBe(true)
    expect(can(null, 'users:read')).toBe(false)
  })
})
