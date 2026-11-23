import type { User } from '@/entities/user/types'

/** Проверка права с учётом роли и флага суперпользователя. */
export function can(user: User | null | undefined, permission: string): boolean {
  if (!user) return false
  if (user.is_superuser) return true
  return user.role.permissions.includes(permission)
}
