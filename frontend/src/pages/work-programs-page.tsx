import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { useMeQuery } from '@/entities/session/hooks'
import { isPrivileged } from '@/entities/user/lib/permissions'
import { useWorkProgramsQuery } from '@/entities/workProgram/hooks'
import { WorkProgramList } from '@/features/workProgram/work-program-list'
import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { Spinner } from '@/shared/ui/spinner'
import { Switch } from '@/shared/ui/switch'

/** Список рабочих программ с группировкой по году набора и учебным планам. */
export default function WorkProgramsPage(): JSX.Element {
  const meQuery = useMeQuery()
  const privileged = isPrivileged(meQuery.data)
  const [onlyOwn, setOnlyOwn] = useState(false)
  const programsQuery = useWorkProgramsQuery({
    only_own: privileged ? onlyOwn : undefined,
    limit: 200,
  })
  const programs = programsQuery.data?.items ?? []
  const total = programsQuery.data?.total ?? 0

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Рабочие программы</h1>
          <p className="mt-1 text-muted-foreground">
            Черновики и готовые программы, сгруппированные по году набора и учебным планам
          </p>
        </div>
        <Button asChild>
          <Link to="/work-programs/new">
            <Plus className="h-4 w-4" />
            Создать
          </Link>
        </Button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="text-sm text-muted-foreground">Всего: {total}</p>
        {privileged ? (
          <div className="flex items-center gap-3">
            <Label htmlFor="only-own">Только мои</Label>
            <Switch id="only-own" checked={onlyOwn} onCheckedChange={setOnlyOwn} />
          </div>
        ) : null}
      </div>

      {programsQuery.isPending ? <Spinner label="Загрузка рабочих программ..." /> : null}
      {programsQuery.isError ? (
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          Не удалось загрузить рабочие программы
        </div>
      ) : null}
      {programsQuery.data && programs.length === 0 ? (
        <div className="rounded-md border border-dashed p-10 text-center text-sm text-muted-foreground">
          Рабочих программ пока нет. Нажмите «Создать», чтобы начать заполнение.
        </div>
      ) : null}
      {programs.length > 0 ? (
        <WorkProgramList
          programs={programs}
          currentUserId={meQuery.data?.id ?? null}
          privileged={privileged}
        />
      ) : null}
    </div>
  )
}
