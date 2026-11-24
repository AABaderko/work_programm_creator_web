import { Lock } from 'lucide-react'
import { useDeleteCmkMutation } from '@/entities/cmk/hooks'
import type { Cmk } from '@/entities/cmk/types'
import type { Department } from '@/entities/department/types'
import type { UserShort } from '@/entities/user/types'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { EditCmkDialog } from '@/features/directories/edit-cmk-dialog'

interface CmksTableProps {
  cmks: Cmk[]
  users: UserShort[]
  departments: Department[]
  canManage: boolean
}

export function CmksTable({ cmks, users, departments, canManage }: CmksTableProps): JSX.Element {
  const deleteMutation = useDeleteCmkMutation()

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Код</TableHead>
          <TableHead>Наименование</TableHead>
          <TableHead>Отделение</TableHead>
          <TableHead>Председатель</TableHead>
          <TableHead>Тип</TableHead>
          <TableHead className="text-right">Действия</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {cmks.map((cmk) => (
          <TableRow key={cmk.id}>
            <TableCell className="font-medium">{cmk.code}</TableCell>
            <TableCell>{cmk.name}</TableCell>
            <TableCell>{cmk.department?.name ?? '—'}</TableCell>
            <TableCell>
              {cmk.chair ? (
                <div>
                  <div>{cmk.chair.full_name}</div>
                  <div className="text-xs text-muted-foreground">{cmk.chair.login}</div>
                </div>
              ) : (
                <span className="text-muted-foreground">Не назначен</span>
              )}
            </TableCell>
            <TableCell>
              <Badge variant={cmk.is_system ? 'secondary' : 'outline'}>
                {cmk.is_system ? 'Системная' : 'Пользовательская'}
              </Badge>
            </TableCell>
            <TableCell>
              <div className="flex justify-end gap-1">
                {canManage ? (
                  <EditCmkDialog cmk={cmk} users={users} departments={departments} />
                ) : null}
                {canManage && cmk.is_system ? (
                  <Button
                    variant="ghost"
                    size="icon"
                    disabled
                    aria-label={`Системную ЦМК ${cmk.code} нельзя удалить`}
                    title="Системную ЦМК нельзя удалить"
                  >
                    <Lock className="h-4 w-4 text-muted-foreground" />
                  </Button>
                ) : null}
                {canManage && !cmk.is_system ? (
                  <DeleteDirectoryDialog
                    entityLabel="ЦМК"
                    name={cmk.name}
                    successMessage="ЦМК удалена"
                    errorMessage="Не удалось удалить ЦМК"
                    isPending={deleteMutation.isPending}
                    ariaLabel={`Удалить ${cmk.code}`}
                    onConfirm={async () => {
                      await deleteMutation.mutateAsync(cmk.id)
                    }}
                  />
                ) : null}
                {!canManage ? <span className="text-sm text-muted-foreground">—</span> : null}
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
