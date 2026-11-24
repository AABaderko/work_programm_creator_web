import { Layers } from 'lucide-react'
import { useCmksQuery } from '@/entities/cmk/hooks'
import { useDepartmentsQuery } from '@/entities/department/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { useUsersQuery } from '@/entities/user/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CreateCmkDialog } from '@/features/directories/create-cmk-dialog'
import { CmksTable } from '@/features/directories/cmks-table'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

/** Справочник ЦМК: отделение и председатель комиссии. */
export default function CmksPage(): JSX.Element {
  const meQuery = useMeQuery()
  const cmksQuery = useCmksQuery()
  const departmentsQuery = useDepartmentsQuery()

  const user = meQuery.data
  const canManage = can(user, 'directories:manage')
  const canReadUsers = can(user, 'users:read')
  const usersQuery = useUsersQuery({ limit: 100 }, canReadUsers)

  const cmks = cmksQuery.data ?? []
  const departments = departmentsQuery.data ?? []
  const users = usersQuery.data?.items ?? []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">ЦМК</h1>
        <p className="mt-1 text-muted-foreground">
          Цикловые методические комиссии: председатель и отделение.
        </p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Layers className="h-5 w-5" />
                Список ЦМК
              </CardTitle>
              <CardDescription>Всего: {cmks.length}</CardDescription>
            </div>
            {canManage ? <CreateCmkDialog users={users} departments={departments} /> : null}
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {cmksQuery.isPending ? <Spinner label="Загружаем ЦМК..." /> : null}
          {cmksQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить ЦМК
            </div>
          ) : null}
          {cmksQuery.data && cmks.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              ЦМК не найдены
            </div>
          ) : null}
          {cmksQuery.data && cmks.length > 0 ? (
            <CmksTable cmks={cmks} users={users} departments={departments} canManage={canManage} />
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
