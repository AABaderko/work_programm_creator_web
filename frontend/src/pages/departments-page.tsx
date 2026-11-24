import { Building2 } from 'lucide-react'
import { useDepartmentsQuery } from '@/entities/department/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { useUsersQuery } from '@/entities/user/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CreateDepartmentDialog } from '@/features/directories/create-department-dialog'
import { DepartmentsTable } from '@/features/directories/departments-table'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

/** Справочник отделений: код, наименование и заведующий. */
export default function DepartmentsPage(): JSX.Element {
  const meQuery = useMeQuery()
  const departmentsQuery = useDepartmentsQuery()

  const user = meQuery.data
  const canManage = can(user, 'directories:manage')
  const canReadUsers = can(user, 'users:read')
  const usersQuery = useUsersQuery({ limit: 100 }, canReadUsers)

  const departments = departmentsQuery.data ?? []
  const users = usersQuery.data?.items ?? []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Отделения</h1>
        <p className="mt-1 text-muted-foreground">
          Справочник отделений. Заведующим можно назначить пользователя системы.
        </p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Building2 className="h-5 w-5" />
                Список отделений
              </CardTitle>
              <CardDescription>Всего: {departments.length}</CardDescription>
            </div>
            {canManage ? <CreateDepartmentDialog users={users} /> : null}
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {departmentsQuery.isPending ? <Spinner label="Загружаем отделения..." /> : null}
          {departmentsQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить отделения
            </div>
          ) : null}
          {departmentsQuery.data && departments.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              Отделения не найдены
            </div>
          ) : null}
          {departmentsQuery.data && departments.length > 0 ? (
            <DepartmentsTable departments={departments} users={users} canManage={canManage} />
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
