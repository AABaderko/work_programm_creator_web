import { Hash } from 'lucide-react'
import { useDepartmentsQuery } from '@/entities/department/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { useSpecialtyDepartmentsQuery } from '@/entities/specialtyDepartment/hooks'
import { can } from '@/entities/user/lib/permissions'
import { SpecialtyDepartmentsTable } from '@/features/directories/specialty-departments-table'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

/** Справочник кодов профессий и специальностей: код добавляется из плана один раз. */
export default function SpecialtyDepartmentsPage(): JSX.Element {
  const meQuery = useMeQuery()
  const specialtiesQuery = useSpecialtyDepartmentsQuery()
  const departmentsQuery = useDepartmentsQuery()

  const specialties = specialtiesQuery.data?.items ?? []
  const departments = departmentsQuery.data ?? []
  const canManage = can(meQuery.data, 'directories:manage')

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Коды профессий и специальностей</h1>
        <p className="mt-1 text-muted-foreground">
          Коды добавляются из учебных планов автоматически и не повторяются. Сначала показаны записи
          без отделения.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-xl">
            <Hash className="h-5 w-5" />
            Список кодов
          </CardTitle>
          <CardDescription>Всего: {specialtiesQuery.data?.total ?? 0}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {specialtiesQuery.isPending || departmentsQuery.isPending ? (
            <Spinner label="Загружаем коды профессий и специальностей..." />
          ) : null}
          {specialtiesQuery.isError || departmentsQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить коды профессий и специальностей
            </div>
          ) : null}
          {specialtiesQuery.data && specialties.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              Коды профессий и специальностей не найдены. Загрузите учебный план
            </div>
          ) : null}
          {specialtiesQuery.data && specialties.length > 0 ? (
            <SpecialtyDepartmentsTable
              specialties={specialties}
              departments={departments}
              canManage={canManage}
            />
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
