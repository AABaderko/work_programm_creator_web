import { BookOpen } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import {
  useEducationalPlanYearsQuery,
  useEducationalPlansQuery,
} from '@/entities/educationalPlan/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CreatePlanDialog } from '@/features/plans/create-plan-dialog'
import { PlanListFilters } from '@/features/plans/plan-list-filters'
import { PlanUploadSection } from '@/features/plans/plan-upload-section'
import { PlansTable } from '@/features/plans/plans-table'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'
import { useDebouncedValue } from '@/shared/lib/useDebouncedValue'
import { useLocalStorageState } from '@/shared/lib/useLocalStorageState'
const PAGE_SIZE = 20
/** Список учебных планов: поиск, фильтр по году начала, пагинация и загрузка файлов. */
export default function EducationalPlansPage(): JSX.Element {
  const [searchParams, setSearchParams] = useSearchParams()
  const meQuery = useMeQuery()
  const search = searchParams.get('search') ?? ''
  const yearParam = searchParams.get('year_begin') ?? ''
  const page = Math.max(1, Number(searchParams.get('page') ?? '1') || 1)
  const canManage = can(meQuery.data, 'plans:manage')
  const debouncedSearch = useDebouncedValue(search)

  // Фильтр по году: приоритет у URL, иначе — сохранённый выбор пользователя
  const [savedYear, setSavedYear] = useLocalStorageState<string | null>(
    'ui.educational-plans.year-filter',
    null,
    {
      validate: (value): value is string | null => value === null || typeof value === 'string',
    },
  )
  const yearsQuery = useEducationalPlanYearsQuery()
  const years = yearsQuery.data ?? []
  const storedYearValid =
    savedYear !== null && /^\d{4}$/.test(savedYear) && years.includes(Number(savedYear))
  const year = /^\d{4}$/.test(yearParam)
    ? yearParam
    : yearParam === '' && storedYearValid
      ? savedYear
      : ''
  const plansQuery = useEducationalPlansQuery({
    search: debouncedSearch || undefined,
    year_begin: year ? Number(year) : undefined,
    skip: (page - 1) * PAGE_SIZE,
    limit: PAGE_SIZE,
  })
  const setParam = (key: string, value: string): void => {
    const next = new URLSearchParams(searchParams)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setSearchParams(next, { replace: true })
  }
  const setYear = (value: string): void => {
    setParam('year_begin', value)
    setSavedYear(value || null)
  }
  const plans = plansQuery.data?.items ?? []
  const total = plansQuery.data?.total ?? 0
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Учебные планы</h1>
        <p className="mt-1 text-muted-foreground">
          {canManage
            ? 'Загрузка файлов .osf/.onf, редактирование и просмотр справочников учебного плана'
            : 'Просмотр учебных планов и данных по ним'}
        </p>
      </div>
      {canManage ? <PlanUploadSection /> : null}
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <CardTitle className="flex items-center gap-2 text-xl">
                <BookOpen className="h-5 w-5" />
                Список планов
              </CardTitle>
              <CardDescription>Всего: {total}</CardDescription>
            </div>
            {canManage ? <CreatePlanDialog /> : null}
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <PlanListFilters
            search={search}
            year={year}
            years={years}
            onSearchChange={(value) => setParam('search', value)}
            onYearChange={(value) => setYear(value)}
          />
          {plansQuery.isPending ? <Spinner label="Загружаем учебные планы..." /> : null}
          {plansQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить учебные планы
            </div>
          ) : null}
          {plansQuery.data && plans.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              Учебные планы не найдены
            </div>
          ) : null}
          {plans.length > 0 ? <PlansTable plans={plans} canManage={canManage} /> : null}
          {totalPages > 1 ? (
            <div className="flex items-center justify-end gap-3">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setParam('page', String(page - 1))}
              >
                Назад
              </Button>
              <span className="text-sm text-muted-foreground">
                Страница {page} из {totalPages}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => setParam('page', String(page + 1))}
              >
                Вперёд
              </Button>
            </div>
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
