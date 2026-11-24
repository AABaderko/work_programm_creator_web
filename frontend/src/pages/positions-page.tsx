import { Briefcase } from 'lucide-react'
import { useMeQuery } from '@/entities/session/hooks'
import { usePositionsQuery } from '@/entities/position/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CreatePositionDialog } from '@/features/directories/create-position-dialog'
import { PositionsTable } from '@/features/directories/positions-table'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

export default function PositionsPage(): JSX.Element {
  const meQuery = useMeQuery()
  const positionsQuery = usePositionsQuery()

  const user = meQuery.data
  const canManage = can(user, 'directories:manage')
  const positions = positionsQuery.data ?? []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Должности</h1>
        <p className="mt-1 text-muted-foreground">
          Справочник должностей. Системные должности нельзя удалить.
        </p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Briefcase className="h-5 w-5" />
                Список должностей
              </CardTitle>
              <CardDescription>Всего: {positions.length}</CardDescription>
            </div>
            {canManage ? <CreatePositionDialog /> : null}
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {positionsQuery.isPending ? <Spinner label="Загружаем должности..." /> : null}
          {positionsQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить должности
            </div>
          ) : null}
          {positionsQuery.data && positions.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              Должности не найдены
            </div>
          ) : null}
          {positionsQuery.data && positions.length > 0 ? (
            <PositionsTable positions={positions} canManage={canManage} />
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
