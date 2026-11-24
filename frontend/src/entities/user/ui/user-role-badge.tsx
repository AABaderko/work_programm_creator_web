import type { Role } from '@/entities/role/types'
import { getRoleColorClasses } from '@/entities/user/lib/role-colors'
import { Badge } from '@/shared/ui/badge'

const ROLE_LABELS: Record<string, string> = {
  admin: 'Администратор',
  manager: 'Менеджер',
  user: 'Пользователь',
}

export function UserRoleBadge({ role }: { role: Role }): JSX.Element {
  return (
    <Badge variant="outline" className={getRoleColorClasses(role.code)}>
      {ROLE_LABELS[role.code] ?? role.name}
    </Badge>
  )
}
