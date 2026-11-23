import type { UserQuery } from '@/entities/user/types'

export const queryKeys = {
  session: ['session'] as const,
  users: ['users'] as const,
  roles: ['roles'] as const,
  userList: (params: UserQuery) => [...queryKeys.users, 'list', params] as const,
}
