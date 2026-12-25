import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronDown, Clock, Download, Eye, FileCheck2 } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { calendarPlansApi } from '@/entities/calendarPlan/api'
import {
  useCalendarPlansQuery,
  useCreateCalendarPlanMutation,
  useDeleteCalendarPlanMutation,
} from '@/entities/calendarPlan/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { isPrivileged } from '@/entities/user/lib/permissions'
import { useWorkProgramsQuery } from '@/entities/workProgram/hooks'
import type { CalendarPlan } from '@/entities/calendarPlan/types'
import type { WorkProgram } from '@/entities/workProgram/types'
import { formatDate } from '@/shared/lib/date'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardHeader } from '@/shared/ui/card'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { useLocalStorageState } from '@/shared/lib/useLocalStorageState'
import { Label } from '@/shared/ui/label'
import { Spinner } from '@/shared/ui/spinner'
import { Switch } from '@/shared/ui/switch'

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
    const groupName = program.group_name ?? '?'
    const planKey = `${groupName}::${program.spec_code}::${program.spec_name}`
    const plans = years.get(program.year_begin) ?? new Map<string, PlanGroup>()
    const group = plans.get(planKey) ?? {
      key: planKey,
      label: `Группа ${groupName} — ${program.spec_code} ${program.spec_name}`,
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

function coursesForProgram(program: WorkProgram): number[] {
  const semesters = program.discipline_semester_numbers ?? []
  const courses = [...new Set(semesters.map((s) => Math.ceil(s / 2)))].sort((a, b) => a - b)
  return courses
}

function semesterLabel(course: number): string {
  const s1 = course * 2 - 1
  const s2 = course * 2
  return `${s1}-${s2} семестр`
}

export default function CalendarPlansPage(): JSX.Element {
  const navigate = useNavigate()
  const meQuery = useMeQuery()
  const privileged = isPrivileged(meQuery.data)
  const [onlyOwn, setOnlyOwn] = useState(false)
  const [openYear, setOpenYear] = useLocalStorageState<number | null>(
    'ui.calendar-plans.open-year',
    null,
    {
      validate: (value): value is number => typeof value === 'number' && Number.isInteger(value),
    },
  )
  const [openPlanByYear, setOpenPlanByYear] = useLocalStorageState<Record<number, string | null>>(
    'ui.calendar-plans.open-plan-by-year',
    {},
    {
      validate: (value): value is Record<number, string | null> =>
        typeof value === 'object' && value !== null && !Array.isArray(value),
    },
  )
  const [openProgramId, setOpenProgramId] = useLocalStorageState<string | null>(
    'ui.calendar-plans.open-program',
    null,
    {
      validate: (value): value is string | null => value === null || typeof value === 'string',
    },
  )
  const [pendingKey, setPendingKey] = useState<string | null>(null)

  const programsQuery = useWorkProgramsQuery({
    only_own: privileged ? onlyOwn : undefined,
    limit: 200,
  })
  const plansQuery = useCalendarPlansQuery({ only_own: privileged ? onlyOwn : undefined })
  const createMutation = useCreateCalendarPlanMutation()
  const deleteMutation = useDeleteCalendarPlanMutation()
  const currentUserId = meQuery.data?.id ?? null

  const programs = useMemo(() => programsQuery.data?.items ?? [], [programsQuery.data?.items])
  const groups = useMemo(() => groupPrograms(programs), [programs])
  const plansByWpCourse = useMemo(() => {
    const map = new Map<string, CalendarPlan>()
    for (const plan of plansQuery.data?.items ?? []) {
      map.set(`${plan.work_program_id}:${plan.course}`, plan)
    }
    return map
  }, [plansQuery.data?.items])

  const effectiveOpenYear =
    openYear !== null && groups.some((g) => g.year === openYear)
      ? openYear
      : (groups[0]?.year ?? null)

  const toggleYear = (year: number): void => {
    const next = effectiveOpenYear === year ? null : year
    setOpenYear(next)
    if (next !== null && !openPlanByYear[next]) {
      const group = groups.find((g) => g.year === next)
      const first = group?.plans[0]?.key ?? null
      if (first) setOpenPlanByYear((p) => ({ ...p, [next]: first }))
    }
  }

  const togglePlan = (year: number, planKey: string): void => {
    setOpenPlanByYear((prev) => ({ ...prev, [year]: prev[year] === planKey ? null : planKey }))
  }

  const downloadFile = async (plan: CalendarPlan, kind: 'docx' | 'pdf') => {
    try {
      const blob = await calendarPlansApi.downloadFile(plan.id, kind)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `ktp-${plan.discipline_name}-${plan.course}.${kind}`
      a.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось скачать файл'))
    }
  }

  const openOrCreate = async (program: WorkProgram, course: number) => {
    const existing = plansByWpCourse.get(`${program.id}:${course}`)
    if (existing) {
      navigate(`/calendar-plans/${existing.id}`)
      return
    }
    const key = `${program.id}:${course}`
    setPendingKey(key)
    try {
      const created = await createMutation.mutateAsync({ work_program_id: program.id, course })
      const plan = created.find((p) => p.course === course) ?? created[0]
      if (plan) {
        toast.success('КТП готов к редактированию')
        navigate(`/calendar-plans/${plan.id}`)
      } else {
        toast.error('Не удалось открыть КТП')
      }
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать КТП'))
    } finally {
      setPendingKey(null)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Календарно-тематические планы</h1>
        <p className="mt-1 text-muted-foreground">
          КТП создаётся только на основе готовой рабочей программы. Выберите дисциплину и курс.
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="text-sm text-muted-foreground">
          Рабочих программ: {programsQuery.data?.total ?? 0}
        </p>
        {privileged ? (
          <div className="flex items-center gap-3">
            <Label htmlFor="only-own">Только мои</Label>
            <Switch id="only-own" checked={onlyOwn} onCheckedChange={setOnlyOwn} />
          </div>
        ) : null}
      </div>

      {programsQuery.isPending || plansQuery.isPending ? <Spinner label="Загрузка..." /> : null}
      {programsQuery.isError ? (
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          Не удалось загрузить рабочие программы
        </div>
      ) : null}

      {!programsQuery.isPending && groups.length === 0 ? (
        <div className="rounded-md border border-dashed p-10 text-center text-sm text-muted-foreground">
          Рабочих программ пока нет.
        </div>
      ) : null}

      <div className="space-y-4">
        {groups.map((yearGroup) => {
          const yearOpen = effectiveOpenYear === yearGroup.year
          return (
            <Card key={yearGroup.year}>
              <CardHeader className="p-0">
                <button
                  type="button"
                  className="flex w-full items-center justify-between gap-3 px-6 py-4 text-left"
                  aria-expanded={yearOpen}
                  onClick={() => toggleYear(yearGroup.year)}
                >
                  <span className="text-base font-semibold">{yearGroup.year}</span>
                  <ChevronDown
                    className={`h-5 w-5 text-muted-foreground transition-transform ${yearOpen ? 'rotate-180' : ''}`}
                  />
                </button>
              </CardHeader>
              {yearOpen ? (
                <CardContent className="space-y-3 border-t pt-4">
                  {yearGroup.plans.map((planGroup) => {
                    const storedPlanKey = openPlanByYear[yearGroup.year]
                    const effectivePlanKey =
                      storedPlanKey != null && yearGroup.plans.some((p) => p.key === storedPlanKey)
                        ? storedPlanKey
                        : (yearGroup.plans[0]?.key ?? null)
                    const planOpen = effectivePlanKey === planGroup.key
                    return (
                      <div key={planGroup.key} className="rounded-md border bg-muted/20">
                        <button
                          type="button"
                          className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left"
                          aria-expanded={planOpen}
                          onClick={() => togglePlan(yearGroup.year, planGroup.key)}
                        >
                          <span className="text-sm font-medium">{planGroup.label}</span>
                          <ChevronDown
                            className={`h-4 w-4 text-muted-foreground transition-transform ${planOpen ? 'rotate-180' : ''}`}
                          />
                        </button>
                        {planOpen ? (
                          <div className="space-y-2 border-t px-4 py-3">
                            {planGroup.programs.map((program) => {
                              const ready = program.is_completed && program.has_docx
                              const courses = coursesForProgram(program)
                              const programOpen = openProgramId === program.id
                              return (
                                <div
                                  key={program.id}
                                  className={`rounded-md border bg-background ${ready ? '' : 'opacity-60'}`}
                                >
                                  <button
                                    type="button"
                                    className="flex w-full flex-wrap items-center justify-between gap-3 px-4 py-3 text-left"
                                    aria-expanded={programOpen}
                                    onClick={() =>
                                      setOpenProgramId(programOpen ? null : program.id)
                                    }
                                  >
                                    <div className="min-w-0">
                                      <div className="font-medium">
                                        {program.discipline_index
                                          ? `${program.discipline_index} `
                                          : ''}
                                        {program.discipline_name}
                                      </div>
                                      <div className="text-xs text-muted-foreground">
                                        Автор: {program.created_by_name ?? '—'} · Обновлено:{' '}
                                        {formatDate(program.updated_at)}
                                      </div>
                                    </div>
                                    <div className="flex items-center gap-2">
                                      {ready ? (
                                        <Badge variant="success" className="gap-1">
                                          <FileCheck2 className="h-3 w-3" />
                                          Готово
                                        </Badge>
                                      ) : (
                                        <Badge variant="secondary" className="gap-1">
                                          <Clock className="h-3 w-3" />
                                          Не готово
                                        </Badge>
                                      )}
                                      <ChevronDown
                                        className={`h-4 w-4 text-muted-foreground transition-transform ${programOpen ? 'rotate-180' : ''}`}
                                      />
                                    </div>
                                  </button>
                                  {programOpen ? (
                                    <div className="space-y-2 border-t px-4 py-3">
                                      {!ready ? (
                                        <div className="text-sm text-muted-foreground">
                                          КТП можно создать только для рабочей программы со статусом
                                          «Готово».
                                        </div>
                                      ) : courses.length === 0 ? (
                                        <div className="text-sm text-muted-foreground">
                                          Не удалось определить курсы по семестрам дисциплины.
                                        </div>
                                      ) : (
                                        courses.map((course) => {
                                          const existing = plansByWpCourse.get(
                                            `${program.id}:${course}`,
                                          )
                                          const key = `${program.id}:${course}`
                                          const pending =
                                            pendingKey === key && createMutation.isPending
                                          const canDelete =
                                            privileged ||
                                            (currentUserId !== null &&
                                              program.created_by_id === currentUserId)
                                          return (
                                            <div
                                              key={course}
                                              className="flex flex-wrap items-center justify-between gap-3 rounded-md border px-3 py-2"
                                            >
                                              <div className="text-sm">
                                                <span className="font-medium">{course} курс</span>
                                                <span className="text-muted-foreground">
                                                  {' '}
                                                  · {semesterLabel(course)}
                                                </span>
                                                {existing ? (
                                                  <span className="ml-2 text-xs text-green-700">
                                                    КТП создан
                                                  </span>
                                                ) : null}
                                              </div>
                                              <div className="flex flex-wrap items-center gap-2">
                                                {existing?.has_docx ? (
                                                  <Button
                                                    size="sm"
                                                    variant="outline"
                                                    aria-label="Скачать DOCX календарно-тематического плана"
                                                    onClick={() =>
                                                      void downloadFile(existing, 'docx')
                                                    }
                                                  >
                                                    <Download className="h-4 w-4" /> DOCX
                                                  </Button>
                                                ) : null}
                                                {existing?.has_pdf ? (
                                                  <Button
                                                    size="sm"
                                                    variant="outline"
                                                    aria-label="Скачать PDF календарно-тематического плана"
                                                    onClick={() =>
                                                      void downloadFile(existing, 'pdf')
                                                    }
                                                  >
                                                    <Download className="h-4 w-4" /> PDF
                                                  </Button>
                                                ) : null}
                                                {existing?.has_docx || existing?.has_pdf ? (
                                                  <Button
                                                    size="sm"
                                                    variant="outline"
                                                    aria-label="Просмотреть календарно-тематический план"
                                                    onClick={() =>
                                                      void calendarPlansApi.openInNewTab(
                                                        existing.id,
                                                        existing.has_pdf ? 'pdf' : 'docx',
                                                      )
                                                    }
                                                  >
                                                    <Eye className="h-4 w-4" />
                                                  </Button>
                                                ) : null}
                                                <Button
                                                  size="sm"
                                                  variant="outline"
                                                  disabled={pending}
                                                  onClick={() => void openOrCreate(program, course)}
                                                >
                                                  {pending
                                                    ? 'Открытие...'
                                                    : existing
                                                      ? 'Редактировать'
                                                      : 'Создать'}
                                                </Button>
                                                {existing && canDelete ? (
                                                  <DeleteDirectoryDialog
                                                    entityLabel="календарно-тематический план"
                                                    name={`${program.discipline_name}, ${course} курс`}
                                                    successMessage="КТП удалён"
                                                    errorMessage="Не удалось удалить КТП"
                                                    isPending={deleteMutation.isPending}
                                                    ariaLabel={`Удалить КТП: ${program.discipline_name}, ${course} курс`}
                                                    onConfirm={() =>
                                                      deleteMutation.mutateAsync(existing.id)
                                                    }
                                                  />
                                                ) : null}
                                              </div>
                                            </div>
                                          )
                                        })
                                      )}
                                    </div>
                                  ) : null}
                                </div>
                              )
                            })}
                          </div>
                        ) : null}
                      </div>
                    )
                  })}
                </CardContent>
              ) : null}
            </Card>
          )
        })}
      </div>
    </div>
  )
}
