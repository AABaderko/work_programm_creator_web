import { useDeleteDepartmentMutation } from '@/entities/department/hooks'
import type { Department } from '@/entities/department/types'
import type { UserShort } from '@/entities/user/types'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { EditDepartmentDialog } from '@/features/directories/edit-department-dialog'

interface DepartmentsTableProps {
  departments: Department[]
  users: UserShort[]
  canManage: boolean
}

export function DepartmentsTable({
  departments,
  users,
  canManage,
}: DepartmentsTableProps): JSX.Element {
  const deleteMutation = useDeleteDepartmentMutation()

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Код</TableHead>
          <TableHead>Наименование</TableHead>
          <TableHead>Заведующий</TableHead>
          <TableHead className="text-right">Действия</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {departments.map((department) => (
          <TableRow key={department.id}>
            <TableCell className="font-medium">{department.code}</TableCell>
            <TableCell>{department.name}</TableCell>
            <TableCell>
              {department.head ? (
                <div>
                  <div>{department.head.full_name}</div>
                  <div className="text-xs text-muted-foreground">{department.head.login}</div>
                </div>
              ) : (
                <span className="text-muted-foreground">Не назначен</span>
              )}
            </TableCell>
            <TableCell>
              <div className="flex justify-end gap-1">
                {canManage ? <EditDepartmentDialog department={department} users={users} /> : null}
                {canManage ? (
                  <DeleteDirectoryDialog
                    entityLabel="отделение"
                    name={department.name}
                    successMessage="Отделение удалено"
                    errorMessage="Не удалось удалить отделение"
                    isPending={deleteMutation.isPending}
                    ariaLabel={`Удалить ${department.code}`}
                    onConfirm={async () => {
                      await deleteMutation.mutateAsync(department.id)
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
