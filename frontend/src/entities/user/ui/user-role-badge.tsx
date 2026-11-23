import { Badge } from '@/shared/ui/badge'
import type { Role } from '@/entities/role/types'

const ROLE_LABELS: Record<string, string> = {
  admin: 'Администратор',
  manager: 'Менеджер',
  user: 'Пользователь',
}

export function UserRoleBadge({ role }: { role: Role }): JSX.Element {
  const variant =
    role.code === 'admin' ? 'default' : role.code === 'manager' ? 'secondary' : 'outline'
  return <Badge variant={variant}>{ROLE_LABELS[role.code] ?? role.name}</Badge>
}
