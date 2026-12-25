import { Link } from 'react-router-dom'
import { ChevronDown, Clock, FileCheck2, FileText } from 'lucide-react'
import { useDeleteWorkProgramMutation } from '@/entities/workProgram/hooks'
import type { WorkProgram } from '@/entities/workProgram/types'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { formatDate } from '@/shared/lib/date'
import { useLocalStorageState } from '@/shared/lib/useLocalStorageState'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardHeader } from '@/shared/ui/card'
import { DownloadWorkProgramFileButton } from './download-work-program-file-button'

interface DeleteContext {
  currentUserId: string | null
  privileged: boolean
}

interface PlanGroup {
  key: string
  label: string
  groupName: string
  programs: WorkProgram[]
}

interface YearGroup {
  year: number
  plans: PlanGroup[]
}

function groupPrograms(programs: WorkProgram[]): YearGroup[] {
  const years = new Map<number, Map<string, PlanGroup>>()
  for (const program of programs) {
    const groupName = program.group_name ?? '—'
    const planKey = `${groupName}::${program.spec_code}::${program.spec_name}`
    const plans = years.get(program.year_begin) ?? new Map<string, PlanGroup>()
    const group = plans.get(planKey) ?? {
      key: planKey,
      label: `Группа ${groupName} • ${program.spec_code} ${program.spec_name}`,
      groupName,
      programs: [],
    }
    group.programs.push(program)
    plans.set(planKey, group)
    years.set(program.year_begin, plans)
  }
  return [...years.entries()]
    .sort(([left], [right]) => right - left)
    .map(([year, plans]) => ({
      year,
      plans: [...plans.values()]
        .sort(
          (left, right) =>
            left.groupName.localeCompare(right.groupName, 'ru', { numeric: true }) ||
            left.label.localeCompare(right.label, 'ru'),
        )
        .map((plan) => ({
          ...plan,
          programs: [...plan.programs].sort((left, right) =>
            `${left.discipline_index ?? ''} ${left.discipline_name}`.localeCompare(
              `${right.discipline_index ?? ''} ${right.discipline_name}`,
              'ru',
              { numeric: true },
            ),
          ),
        })),
    }))
}

function ProgramRow({
  program,
  deleteContext,
}: {
  program: WorkProgram
  deleteContext: DeleteContext
}): JSX.Element {
  const deleteMutation = useDeleteWorkProgramMutation()
  const canDelete =
    deleteContext.privileged ||
    (deleteContext.currentUserId !== null && program.created_by_id === deleteContext.currentUserId)
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border bg-background px-4 py-3">
      <div className="min-w-0 space-y-1">
        <Link
          to={`/work-programs/${program.id}`}
          className="font-medium hover:text-primary hover:underline"
        >
          {program.discipline_index ? `${program.discipline_index} ` : ''}
          {program.discipline_name}
        </Link>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
          <span>Автор: {program.created_by_name ?? '—'}</span>
          <span>Обновлено: {formatDate(program.updated_at)}</span>
          <span>Шаг {program.current_step} из 8</span>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {program.is_completed ? (
          <Badge variant="success" className="gap-1">
            <FileCheck2 className="h-3 w-3" />
            Готов
          </Badge>
        ) : (
          <Badge variant="secondary" className="gap-1">
            <Clock className="h-3 w-3" />
            Черновик
          </Badge>
        )}
        {program.is_completed && program.has_docx && program.docx_file_name ? (
          <DownloadWorkProgramFileButton
            workProgramId={program.id}
            kind="docx"
            fileName={program.docx_file_name}
          />
        ) : null}
        {program.is_completed && program.has_pdf && program.pdf_file_name ? (
          <DownloadWorkProgramFileButton
            workProgramId={program.id}
            kind="pdf"
            fileName={program.pdf_file_name}
          />
        ) : null}
        <Button variant="outline" size="sm" asChild>
          <Link to={`/work-programs/${program.id}`}>
            <FileText className="h-4 w-4" />
            {program.is_completed ? 'Открыть' : 'Продолжить'}
          </Link>
        </Button>
        {canDelete ? (
          <DeleteDirectoryDialog
            entityLabel="рабочую программу"
            name={program.discipline_name}
            successMessage="Рабочая программа удалена"
            errorMessage="Не удалось удалить рабочую программу"
            isPending={deleteMutation.isPending}
            ariaLabel={`Удалить: ${program.discipline_name}`}
            onConfirm={() => deleteMutation.mutateAsync(program.id)}
          />
        ) : null}
      </div>
    </div>
  )
}

function PlanDisclosure({
  plan,
  open,
  onToggle,
  deleteContext,
}: {
  plan: PlanGroup
  open: boolean
  onToggle: () => void
  deleteContext: DeleteContext
}): JSX.Element {
  return (
    <div className="rounded-md border">
      <button
        type="button"
        className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-muted/40"
        aria-expanded={open}
        onClick={onToggle}
      >
        <div className="min-w-0">
          <h3 className="text-sm font-semibold">{plan.label}</h3>
          <p className="text-xs text-muted-foreground">Программ: {plan.programs.length}</p>
        </div>
        <ChevronDown
          className={`h-4 w-4 shrink-0 text-muted-foreground transition-transform ${open ? 'rotate-180' : ''}`}
        />
      </button>
      {open ? (
        <div className="space-y-2 border-t p-3">
          {plan.programs.map((program) => (
            <ProgramRow key={program.id} program={program} deleteContext={deleteContext} />
          ))}
        </div>
      ) : null}
    </div>
  )
}

export function WorkProgramList({
  programs,
  currentUserId,
  privileged,
}: {
  programs: WorkProgram[]
  currentUserId: string | null
  privileged: boolean
}): JSX.Element {
  const groups = groupPrograms(programs)
  const deleteContext: DeleteContext = { currentUserId, privileged }
  const [openYear, setOpenYear] = useLocalStorageState<number | null>(
    'ui.work-programs.open-year',
    null,
    {
      validate: (value): value is number => typeof value === 'number' && Number.isInteger(value),
    },
  )
  const [openPlanByYear, setOpenPlanByYear] = useLocalStorageState<Record<number, string | null>>(
    'ui.work-programs.open-plan-by-year',
    {},
    {
      validate: (value): value is Record<number, string | null> =>
        typeof value === 'object' && value !== null && !Array.isArray(value),
    },
  )

  const effectiveOpenYear =
    openYear !== null && groups.some((g) => g.year === openYear)
      ? openYear
      : (groups[0]?.year ?? null)
  const toggleYear = (year: number): void => {
    const next = effectiveOpenYear === year ? null : year
    setOpenYear(next)
    if (next !== null && openPlanByYear[next] === undefined) {
      const group = groups.find((item) => item.year === next)
      const firstPlanKey = group?.plans[0]?.key ?? null
      setOpenPlanByYear((plans) => ({ ...plans, [next]: firstPlanKey }))
    }
  }

  const togglePlan = (year: number, planKey: string): void => {
    setOpenPlanByYear((current) => ({
      ...current,
      [year]: current[year] === planKey ? null : planKey,
    }))
  }
  const effectivePlanKey = (year: number, plans: PlanGroup[]): string | null => {
    const storedPlanKey = openPlanByYear[year]
    if (storedPlanKey != null && plans.some((item) => item.key === storedPlanKey)) {
      return storedPlanKey
    }
    return plans[0]?.key ?? null
  }

  return (
    <div className="space-y-4">
      {groups.map((yearGroup) => {
        const yearOpen = effectiveOpenYear === yearGroup.year
        return (
          <Card key={yearGroup.year}>
            <CardHeader className="pb-3">
              <button
                type="button"
                className="flex w-full items-center justify-between gap-3 text-left"
                aria-expanded={yearOpen}
                onClick={() => toggleYear(yearGroup.year)}
              >
                <h2 className="text-xl font-semibold">Год набора: {yearGroup.year}</h2>
                <ChevronDown
                  className={`h-5 w-5 shrink-0 text-muted-foreground transition-transform ${yearOpen ? 'rotate-180' : ''}`}
                />
              </button>
            </CardHeader>
            {yearOpen ? (
              <CardContent className="space-y-3">
                {yearGroup.plans.map((plan) => (
                  <PlanDisclosure
                    key={plan.key}
                    plan={plan}
                    open={effectivePlanKey(yearGroup.year, yearGroup.plans) === plan.key}
                    onToggle={() => togglePlan(yearGroup.year, plan.key)}
                    deleteContext={deleteContext}
                  />
                ))}
              </CardContent>
            ) : null}
          </Card>
        )
      })}
    </div>
  )
}
