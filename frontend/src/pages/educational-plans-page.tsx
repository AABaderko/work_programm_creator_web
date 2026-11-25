import { BookOpen, Search } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { useEducationalPlansQuery } from '@/entities/educationalPlan/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CreatePlanDialog } from '@/features/plans/create-plan-dialog'
import { PlanUploadForm } from '@/features/plans/plan-upload-form'
import { PlansTable } from '@/features/plans/plans-table'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Spinner } from '@/shared/ui/spinner'
import { Switch } from '@/shared/ui/switch'

const PAGE_SIZE = 20

/** Список учебных планов: поиск, фильтр по группе, пагинация и загрузка файлов. */
export default function EducationalPlansPage(): JSX.Element {
  const [searchParams, setSearchParams] = useSearchParams()
  const meQuery = useMeQuery()

  const search = searchParams.get('search') ?? ''
  const group = searchParams.get('group_name') ?? ''
  const page = Math.max(1, Number(searchParams.get('page') ?? '1') || 1)
  const showArchived = searchParams.get('archived') === '1'
  const canManage = can(meQuery.data, 'plans:manage')

  const plansQuery = useEducationalPlansQuery({
    search: search || undefined,
    group_name: group || undefined,
    skip: (page - 1) * PAGE_SIZE,
    limit: PAGE_SIZE,
    include_archived: showArchived,
  })

  const setParam = (key: string, value: string): void => {
    const next = new URLSearchParams(searchParams)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setSearchParams(next)
  }

  const plans = plansQuery.data?.items ?? []
  const total = plansQuery.data?.total ?? 0
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Учебные планы</h1>
        <p className="mt-1 text-muted-foreground">
          Загрузка файлов .osf/.onf, редактирование и просмотр справочников учебного плана
        </p>
      </div>

      {canManage ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Загрузить учебный план</CardTitle>
            <CardDescription>
              Перетащите файлы или выберите их кнопкой. Группа подставится из имени файла — при
              необходимости её можно изменить перед загрузкой
            </CardDescription>
          </CardHeader>
          <CardContent>
            <PlanUploadForm />
          </CardContent>
        </Card>
      ) : null}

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
          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                className="pl-9"
                placeholder="Поиск по шифру или названию"
                value={search}
                onChange={(event) => setParam('search', event.target.value)}
              />
            </div>
            <Input
              className="sm:w-56"
              placeholder="Фильтр по группе"
              value={group}
              onChange={(event) => setParam('group_name', event.target.value)}
            />
          </div>
          <div className="flex items-center gap-2">
            <Switch
              id="show-archived"
              checked={showArchived}
              onCheckedChange={(checked) => setParam('archived', checked ? '1' : '')}
            />
            <Label htmlFor="show-archived">Показать архив</Label>
          </div>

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
