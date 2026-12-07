import type { User } from '@/entities/user/types'

/** Проверка права с учётом роли и флага суперпользователя. */
export function can(user: User | null | undefined, permission: string): boolean {
  if (!user) return false
  if (user.is_superuser) return true
  return user.role.permissions.includes(permission)
}

/** Администратор и менеджер видят рабочие программы всех пользователей. */
export function isPrivileged(user: User | null | undefined): boolean {
  if (!user) return false
  return user.is_superuser || user.role.code === 'admin' || user.role.code === 'manager'
}
