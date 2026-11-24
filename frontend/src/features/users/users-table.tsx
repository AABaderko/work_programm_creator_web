import { formatDateTime } from '@/entities/user/lib/format'
import { UserRoleBadge } from '@/entities/user/ui/user-role-badge'
import type { User } from '@/entities/user/types'
import { Badge } from '@/shared/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import { DeleteUserDialog } from '@/features/users/delete-user-dialog'
import { EditUserDialog } from '@/features/users/edit-user-dialog'

interface UsersTableProps {
  users: User[]
  canEdit: boolean
  canDelete: boolean
}

export function UsersTable({ users, canEdit, canDelete }: UsersTableProps): JSX.Element {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Логин</TableHead>
          <TableHead>ФИО</TableHead>
          <TableHead>Email</TableHead>
          <TableHead>Должность</TableHead>
          <TableHead>ЦМК</TableHead>
          <TableHead>Роль</TableHead>
          <TableHead>Статус</TableHead>
          <TableHead>Создан</TableHead>
          <TableHead className="text-right">Действия</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {users.map((user) => (
          <TableRow key={user.id}>
            <TableCell className="font-medium">{user.login}</TableCell>
            <TableCell>{user.full_name}</TableCell>
            <TableCell className="text-muted-foreground">{user.email}</TableCell>
            <TableCell>{user.position?.name ?? '—'}</TableCell>
            <TableCell>{user.cmk?.name ?? '—'}</TableCell>
            <TableCell>
              <UserRoleBadge role={user.role} />
            </TableCell>
            <TableCell>
              <Badge variant={user.is_active ? 'success' : 'secondary'}>
                {user.is_active ? 'Активен' : 'Отключён'}
              </Badge>
            </TableCell>
            <TableCell className="text-muted-foreground">
              {formatDateTime(user.created_at)}
            </TableCell>
            <TableCell>
              <div className="flex justify-end gap-1">
                {canEdit ? <EditUserDialog user={user} /> : null}
                {canDelete ? <DeleteUserDialog user={user} /> : null}
                {!canEdit && !canDelete ? (
                  <span className="text-sm text-muted-foreground">—</span>
                ) : null}
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
