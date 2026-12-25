import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  ChevronDown,
  ChevronUp,
  Download,
  Eye,
  FileText,
  Plus,
  RefreshCw,
  Scissors,
  Trash2,
} from 'lucide-react'
import { toast } from 'sonner'
import { getAllowedHoursFromError, getErrorMessage } from '@/api/errors'
import { calendarPlansApi } from '@/entities/calendarPlan/api'
import type {
  CalendarPlanDetail,
  CalendarPlanUpdatePayload,
  GoalData,
  HoursTableRow,
  LessonPartialPayload,
} from '@/entities/calendarPlan/types'
import { GoalTemplateEditor } from '@/entities/calendarPlan/ui/GoalTemplateEditor'
import { cn } from '@/shared/lib/utils'
import { notifySaveError, notifySaved, notifySaving } from '@/shared/ui/save-status'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import {
  useCalendarPlanQuery,
  useCalendarPlanSettingsQuery,
  useCreateCalendarPlanLessonMutation,
  useDeleteCalendarPlanLessonMutation,
  useGenerateCalendarPlanMutation,
  useMoveCalendarPlanLessonMutation,
  useSplitCalendarPlanLessonMutation,
  useUpdateCalendarPlanLessonMutation,
  useUpdateCalendarPlanMutation,
} from '@/entities/calendarPlan/hooks'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Spinner } from '@/shared/ui/spinner'
import { Textarea } from '@/shared/ui/textarea'
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/shared/ui/dialog'

interface LessonRow {
  id: string
  number: number
  themeTitle: string
  hours: number
  goalData: GoalData | null
  lessonType: string
  lessonKind: string
  homework: string
  locked: boolean
  availableKinds: string[]
  semester: number | null
  sourceThemeId: string | null
  rpSectionId: string | null
  rpSectionTitle: string | null
  rpSectionNumber: number | null
  rpSectionHoursText: string | null
  rpThemeTitle: string | null
  rpThemeNumber: string | null
  rpThemeHoursText: string | null
}

interface SectionGroup {
  key: string
  sectionId: string | null
  title: string
  number: number | null
  hoursText: string | null
  themes: ThemeGroup[]
}

interface ThemeGroup {
  key: string
  themeId: string | null
  title: string
  number: string | null
  hoursText: string | null
  lessons: LessonRow[]
}

interface SemesterGroup {
  key: string
  semester: number
  title: string
  usedHours: number
  sections: SectionGroup[]
  courseProject: LessonRow[]
  attestation: LessonRow[]
}

interface LessonSelectOption {
  value: string
  label: string
}

/** Пара «план / выставлено» как в сводной таблице часов: расхождение обведено рамкой
 * (жёлтой при переборе у плана, голубой при недоборе у выставленного). */
function HoursPair({
  plan,
  used,
  className,
}: {
  plan: number
  used: number
  className?: string
}): JSX.Element {
  return (
    <span
      className={cn(
        'mx-auto grid w-28 grid-cols-2 overflow-hidden rounded-md border text-xs',
        className,
      )}
    >
      <span
        className={cn(
          'border-r px-1.5 py-1 text-center tabular-nums',
          used > plan
            ? 'font-semibold text-amber-900 ring-2 ring-inset ring-amber-500 dark:text-amber-200'
            : 'bg-muted/50',
        )}
        title="План из рабочей программы"
      >
        {plan}
      </span>
      <span
        className={cn(
          'px-1.5 py-1 text-center tabular-nums',
          used > plan && 'font-semibold text-amber-900 dark:text-amber-200',
          used < plan &&
            'font-semibold text-sky-900 ring-2 ring-inset ring-sky-500 dark:text-sky-200',
        )}
        title="Выставлено в занятиях"
      >
        {used}
      </span>
    </span>
  )
}

/** Выпадающий список в ячейке таблицы: показывает полный текст выбранного
 * варианта и переносит его, если текст не вмещается. */
function LessonSelect({
  value,
  options,
  onChange,
}: {
  value: string
  options: LessonSelectOption[]
  onChange: (value: string) => void
}): JSX.Element {
  const safeOptions = options.filter((o) => o.value !== '')
  const selected = safeOptions.some((o) => o.value === value) ? value : undefined
  return (
    <Select value={selected} onValueChange={onChange}>
      <SelectTrigger className="h-auto min-h-8 w-full min-w-0 whitespace-normal py-1 text-xs [&>span]:min-w-0 [&>span]:flex-1 [&>span]:break-words [&>span]:text-center">
        <SelectValue placeholder="—" />
      </SelectTrigger>
      <SelectContent className="max-h-72">
        {safeOptions.map((option) => (
          <SelectItem key={option.value} value={option.value} className="whitespace-normal text-xs">
            {option.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}

function hoursUsed(rows: LessonRow[]): number {
  return rows.reduce((sum, row) => sum + (Number(row.hours) || 0), 0)
}

function buildGroups(detail: CalendarPlanDetail): SemesterGroup[] {
  const bySemester = new Map<number, LessonRow[]>()
  for (const lesson of detail.lessons) {
    const sem = lesson.semester ?? detail.semesters[0] ?? 0
    const row: LessonRow = {
      id: lesson.id,
      number: lesson.lesson_number,
      themeTitle: lesson.theme_title,
      hours: lesson.hours,
      goalData: lesson.goal_data,
      lessonType: lesson.lesson_type,
      lessonKind: lesson.lesson_kind,
      homework: lesson.homework ?? '',
      semester: lesson.semester,
      sourceThemeId: lesson.source_theme_id,
      locked: lesson.is_locked,
      availableKinds: lesson.theme_available_kinds ?? [],
      rpSectionId: lesson.rp_section_id,
      rpSectionTitle: lesson.rp_section_title,
      rpSectionNumber: lesson.rp_section_number,
      rpSectionHoursText: lesson.rp_section_hours_text,
      rpThemeTitle: lesson.rp_theme_title,
      rpThemeNumber: lesson.rp_theme_number,
      rpThemeHoursText: lesson.rp_theme_hours_text,
    }
    const list = bySemester.get(sem) ?? []
    list.push(row)
    bySemester.set(sem, list)
  }

  return (detail.semesters ?? [...bySemester.keys()])
    .filter((sem) => bySemester.has(sem))
    .map((sem) => {
      const allRows = bySemester.get(sem) ?? []
      const rows = allRows.filter((row) => !row.locked)
      const attestation = allRows.filter((row) => row.locked)
      // Занятия курсового проектирования — вне разделов, но учитываются в часах.
      const courseProject = rows.filter((row) => row.sourceThemeId === null)
      const themedRows = rows.filter((row) => row.sourceThemeId !== null)
      const bySection = new Map<string, LessonRow[]>()
      for (const row of themedRows) {
        const key = `${row.rpSectionNumber ?? 'x'}:${row.rpSectionTitle ?? ''}`
        const list = bySection.get(key) ?? []
        list.push(row)
        bySection.set(key, list)
      }
      return {
        key: `sem-${sem}`,
        semester: sem,
        title: `Семестр ${sem}`,
        usedHours: hoursUsed(rows),
        sections: [...bySection.entries()].map(([, sectionRows]) => {
          const first = sectionRows[0]
          const byTheme = new Map<string, LessonRow[]>()
          for (const row of sectionRows) {
            const key = `${row.rpThemeNumber ?? 'x'}:${row.rpThemeTitle ?? ''}`
            const list = byTheme.get(key) ?? []
            list.push(row)
            byTheme.set(key, list)
          }
          return {
            key: first?.rpSectionTitle || 'no-section',
            sectionId: first?.rpSectionId ?? null,
            title: first?.rpSectionTitle || 'Без раздела',
            number: first?.rpSectionNumber ?? null,
            hoursText: first?.rpSectionHoursText ?? null,
            themes: [...byTheme.entries()].map(([, themeRows]) => {
              const themeFirst = themeRows[0]
              return {
                key: themeFirst?.rpThemeTitle || 'no-theme',
                themeId: themeFirst?.sourceThemeId ?? null,
                title: themeFirst?.rpThemeTitle || 'Тема',
                number: themeFirst?.rpThemeNumber ?? null,
                hoursText: themeFirst?.rpThemeHoursText ?? null,
                lessons: themeRows,
              }
            }),
          }
        }),
        courseProject,
        attestation,
      }
    })
}

export default function CalendarPlanDetailPage(): JSX.Element {
  const { calendarPlanId = '' } = useParams()
  const planQuery = useCalendarPlanQuery(calendarPlanId)
  const settingsQuery = useCalendarPlanSettingsQuery()
  const updateTitleMutation = useUpdateCalendarPlanMutation(calendarPlanId)
  const updateLessonMutation = useUpdateCalendarPlanLessonMutation(calendarPlanId)
  const generateMutation = useGenerateCalendarPlanMutation(calendarPlanId)
  const createLessonMutation = useCreateCalendarPlanLessonMutation(calendarPlanId)
  const splitLessonMutation = useSplitCalendarPlanLessonMutation(calendarPlanId)
  const deleteLessonMutation = useDeleteCalendarPlanLessonMutation(calendarPlanId)
  const moveLessonMutation = useMoveCalendarPlanLessonMutation(calendarPlanId)
  const [splitTarget, setSplitTarget] = useState<LessonRow | null>(null)
  const [splitHours, setSplitHours] = useState('1')

  const plan = planQuery.data
  const kinds = useMemo(
    () => (settingsQuery.data?.lesson_kinds ?? []).filter((k) => k.enabled),
    [settingsQuery.data?.lesson_kinds],
  )
  const kindMap = useMemo(() => new Map(kinds.map((k) => [k.code, k])), [kinds])
  const themeHoursStatus = useMemo(
    () => new Map((plan?.theme_hours_status ?? []).map((s) => [s.theme_id, s])),
    [plan?.theme_hours_status],
  )
  const sectionHoursStatus = useMemo(
    () => new Map((plan?.section_hours_status ?? []).map((s) => [s.section_id, s])),
    [plan?.section_hours_status],
  )

  const [title, setTitle] = useState({
    teacher: '',
    deputy: '',
    cmkChair: '',
  })
  const [groups, setGroups] = useState<SemesterGroup[]>([])
  const pendingRef = useRef<Map<string, number>>(new Map())

  // Несохранённые локальные правки по занятиям: переживают ответ сервера,
  // иначе отклик автосохранения затирает символы, введённые во время запроса.
  const pendingEditsRef = useRef<Map<string, LessonPartialPayload>>(new Map())
  const editVersionRef = useRef<Map<string, number>>(new Map())
  const savedVersionRef = useRef<Map<string, number>>(new Map())

  const applyPendingEdits = useCallback((groups: SemesterGroup[]): SemesterGroup[] => {
    const pending = pendingEditsRef.current
    if (pending.size === 0) return groups
    const apply = (row: LessonRow): LessonRow => {
      const p = pending.get(row.id)
      if (!p) return row
      return {
        ...row,
        ...(p.theme_title !== undefined ? { themeTitle: p.theme_title } : {}),
        ...(p.hours !== undefined ? { hours: p.hours } : {}),
        ...(p.goal_data !== undefined ? { goalData: p.goal_data } : {}),
        ...(p.lesson_type !== undefined ? { lessonType: p.lesson_type } : {}),
        ...(p.lesson_kind !== undefined ? { lessonKind: p.lesson_kind } : {}),
        ...(p.homework !== undefined ? { homework: p.homework ?? '' } : {}),
      }
    }
    return groups.map((sem) => ({
      ...sem,
      attestation: sem.attestation.map(apply),
      courseProject: sem.courseProject.map(apply),
      sections: sem.sections.map((section) => ({
        ...section,
        themes: section.themes.map((theme) => ({
          ...theme,
          lessons: theme.lessons.map(apply),
        })),
      })),
    }))
  }, [])

  useEffect(() => {
    if (!plan) return
    setTitle({
      teacher: plan.teacher_name ?? '',
      deputy: plan.deputy_director_name ?? '',
      cmkChair: plan.cmk_chair_name ?? '',
    })
    setGroups(applyPendingEdits(buildGroups(plan)))
  }, [plan, applyPendingEdits])

  const runLessonSaveRef = useRef<(lessonId: string, allowHoursRetry?: boolean) => Promise<void>>(
    () => Promise.resolve(),
  )
  const runLessonSave = useCallback(
    (lessonId: string, allowHoursRetry = true): Promise<void> => {
      const payload = pendingEditsRef.current.get(lessonId)
      if (!payload) return Promise.resolve()
      savedVersionRef.current.set(lessonId, editVersionRef.current.get(lessonId) ?? 0)
      notifySaving()
      return updateLessonMutation
        .mutateAsync({ lessonId, payload })
        .then(() => {
          // Убираем накопленную правку, только если во время запроса
          // не появились новые (иначе их перекроет следующий автосейв).
          notifySaved()
          if (
            (editVersionRef.current.get(lessonId) ?? 0) ===
            (savedVersionRef.current.get(lessonId) ?? 0)
          ) {
            pendingEditsRef.current.delete(lessonId)
          }
        })
        .catch((error) => {
          notifySaveError()
          // Часы отклонены сервером: подставляем допустимый максимум и сохраняем его.
          const allowed = getAllowedHoursFromError(error)
          const pending = pendingEditsRef.current.get(lessonId)
          const overLimit =
            allowed !== null && pending?.hours !== undefined && pending.hours > allowed
          if (overLimit && pending) {
            pendingEditsRef.current.set(lessonId, { ...pending, hours: allowed })
            setGroups((prev) =>
              prev.map((sem) => ({
                ...sem,
                attestation: sem.attestation.map((row) =>
                  row.id === lessonId && row.hours > allowed ? { ...row, hours: allowed } : row,
                ),
                courseProject: sem.courseProject.map((row) =>
                  row.id === lessonId && row.hours > allowed ? { ...row, hours: allowed } : row,
                ),
                sections: sem.sections.map((section) => ({
                  ...section,
                  themes: section.themes.map((theme) => ({
                    ...theme,
                    lessons: theme.lessons.map((row) =>
                      row.id === lessonId && row.hours > allowed ? { ...row, hours: allowed } : row,
                    ),
                  })),
                })),
              })),
            )
            if (allowHoursRetry) {
              // Один повтор: скорректированное значение проходит лимит.
              void runLessonSaveRef.current(lessonId, false)
            }
          }
          toast.error(getErrorMessage(error, 'Не удалось сохранить занятие'))
          if (!overLimit) {
            planQuery.refetch()
          }
        })
    },
    [updateLessonMutation, planQuery],
  )
  useEffect(() => {
    runLessonSaveRef.current = runLessonSave
  }, [runLessonSave])

  const saveLessonDebounced = useCallback(
    (lessonId: string) => {
      const timerKey = `t:${lessonId}`
      const existing = pendingRef.current.get(timerKey)
      if (existing !== undefined) {
        window.clearTimeout(existing)
      }
      pendingRef.current.set(
        timerKey,
        window.setTimeout(() => void runLessonSave(lessonId), 700),
      )
    },
    [runLessonSave],
  )

  /** Дожидаемся отложенных автосохранений: перед генерацией часовое сравнение должно видеть правки. */
  const flushPendingSaves = useCallback(async (): Promise<void> => {
    const timers = [...pendingRef.current.entries()]
    pendingRef.current.clear()
    for (const [key, timer] of timers) {
      window.clearTimeout(timer)
      await runLessonSave(key.slice(2))
    }
  }, [runLessonSave])

  const patchLesson = (row: LessonRow, patch: Partial<LessonRow>) => {
    const apply = (l: LessonRow) => (l.id === row.id ? { ...l, ...patch } : l)
    setGroups((prev) =>
      prev.map((sem) => ({
        ...sem,
        attestation: sem.attestation.map(apply),
        courseProject: sem.courseProject.map(apply),
        sections: sem.sections.map((section) => ({
          ...section,
          themes: section.themes.map((theme) => ({
            ...theme,
            lessons: theme.lessons.map(apply),
          })),
        })),
      })),
    )
    const payload: LessonPartialPayload = {}
    if (patch.themeTitle !== undefined) payload.theme_title = patch.themeTitle
    if (patch.hours !== undefined) payload.hours = patch.hours
    if (patch.lessonKind !== undefined) payload.lesson_kind = patch.lessonKind
    if (patch.lessonType !== undefined) payload.lesson_type = patch.lessonType
    if (patch.goalData !== undefined) payload.goal_data = patch.goalData
    if (patch.homework !== undefined) payload.homework = patch.homework
    // Накапливаем правки: сохраняется последнее состояние всех полей занятия.
    pendingEditsRef.current.set(row.id, {
      ...(pendingEditsRef.current.get(row.id) ?? {}),
      ...payload,
    })
    editVersionRef.current.set(row.id, (editVersionRef.current.get(row.id) ?? 0) + 1)
    saveLessonDebounced(row.id)
  }

  const onKindChange = (row: LessonRow, code: string) => {
    const kind = kindMap.get(code)
    patchLesson(row, {
      lessonKind: code,
      lessonType: kind?.lesson_types[0]?.name ?? '',
      goalData: null,
    })
  }

  const onTypeChange = (row: LessonRow, typeName: string) => {
    patchLesson(row, { lessonType: typeName, goalData: null })
  }

  const onError = (error: unknown, fallback: string) => {
    toast.error(getErrorMessage(error, fallback))
  }

  /** Автосохранение подписи: статус дублируется плавающим индикатором. */
  const saveTitle = (payload: CalendarPlanUpdatePayload): Promise<void> => {
    notifySaving()
    return updateTitleMutation
      .mutateAsync(payload)
      .then(() => {
        notifySaved()
      })
      .catch((error: unknown) => {
        notifySaveError()
        throw error
      })
  }

  const onAddLesson = (theme: ThemeGroup) => {
    const last = theme.lessons[theme.lessons.length - 1]
    createLessonMutation
      .mutateAsync({
        after_lesson_id: last?.id ?? null,
        theme_title: '',
        hours: 1,
        lesson_kind: '',
      })
      .catch((error) => onError(error, 'Не удалось добавить занятие'))
  }

  const onAddCourseProject = (sem: SemesterGroup) => {
    const last = sem.courseProject[sem.courseProject.length - 1]
    // Вид занятия определяется на сервере по типу из РП.
    createLessonMutation
      .mutateAsync({
        after_lesson_id: last?.id ?? null,
        theme_title: '',
        hours: 1,
        lesson_kind: 'course_project',
        semester: sem.semester,
      })
      .catch((error) => onError(error, 'Не удалось добавить занятие'))
  }

  const onSplit = () => {
    if (!splitTarget) return
    const hours = Number(splitHours)
    if (!Number.isFinite(hours) || hours < 1) {
      toast.error('Укажите количество часов для новой строки')
      return
    }
    splitLessonMutation
      .mutateAsync({ lessonId: splitTarget.id, hours })
      .then(() => setSplitTarget(null))
      .catch((error) => onError(error, 'Не удалось разбить занятие'))
  }

  const onDelete = (row: LessonRow) => {
    deleteLessonMutation
      .mutateAsync(row.id)
      .catch((error) => onError(error, 'Не удалось удалить занятие'))
  }

  const onMove = (row: LessonRow, direction: 'up' | 'down') => {
    moveLessonMutation
      .mutateAsync({ lessonId: row.id, direction })
      .catch((error) => onError(error, 'Не удалось переместить занятие'))
  }

  const onGenerate = async () => {
    try {
      // Отложенные автосохранения должны уйти на сервер до генерации,
      // иначе она пройдёт по часам без последних правок.
      await flushPendingSaves()
      await generateMutation.mutateAsync()
      toast.success('Документ КТП сформирован (DOCX и PDF)')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сформировать КТП'))
    }
  }

  const download = async (kind: 'docx' | 'pdf') => {
    try {
      const blob = await calendarPlansApi.downloadFile(calendarPlanId, kind)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      // Имя как у сформированного файла: «КТП <группа> <дисциплина> <учебный год>».
      const nameParts = [plan?.group_name, plan?.discipline_name, plan?.academic_year].filter(
        Boolean,
      )
      a.download = `КТП ${nameParts.join(' ')}.${kind}`
      a.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось скачать файл'))
    }
  }

  if (planQuery.isPending || settingsQuery.isPending) {
    return <Spinner label="Загрузка КТП..." />
  }
  if (planQuery.isError || !plan) {
    return (
      <div className="space-y-4">
        <Button variant="outline" asChild>
          <Link to="/calendar-plans">
            <ArrowLeft className="h-4 w-4" />К списку КТП
          </Link>
        </Button>
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          Не удалось загрузить КТП
        </div>
      </div>
    )
  }

  const hoursTable = (rows: HoursTableRow[]) => {
    const visible = rows
    if (visible.length === 0) {
      return null
    }
    return (
      <div className="overflow-x-auto rounded-md border">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b bg-muted/40 text-left text-muted-foreground">
              <th className="p-2 min-w-44">Вид часов</th>
              {(plan?.semesters ?? []).map((sem) => (
                <th key={sem} className="p-2 text-center">
                  Семестр {sem}
                </th>
              ))}
              <th className="p-2 text-center">За курс</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((row) => {
              const deficit = row.cells.reduce(
                (sum, cell) => sum + Math.max(0, cell.plan - cell.used),
                0,
              )
              return (
                <tr
                  key={row.source}
                  className={cn(
                    'border-b last:border-b-0',
                    row.exceeded && 'bg-amber-100/60 dark:bg-amber-950/30',
                    !row.exceeded && row.underfilled && 'bg-sky-100/60 dark:bg-sky-950/30',
                  )}
                >
                  <td className="p-2 font-medium">
                    {row.label}
                    {row.exceeded ? (
                      <span className="ml-2 text-xs font-normal text-amber-700 dark:text-amber-400">
                        превышение
                      </span>
                    ) : null}
                    {row.underfilled && deficit > 0 ? (
                      <span className="ml-2 text-xs font-normal text-sky-700 dark:text-sky-400">
                        не хватает {deficit} ч
                      </span>
                    ) : null}
                  </td>
                  {row.cells.map((cell) => (
                    <td key={cell.semester} className="p-1 text-center">
                      {row.split ? (
                        <HoursPair plan={cell.plan} used={cell.used} />
                      ) : (
                        <div
                          className="mx-auto w-28 rounded-md border bg-muted/50 px-1.5 py-1 text-xs tabular-nums"
                          title="Часы из учебного плана (не распределяются)"
                        >
                          {cell.plan}
                        </div>
                      )}
                    </td>
                  ))}
                  <td className="p-1 text-center">
                    {row.split ? (
                      <HoursPair
                        plan={row.total_plan}
                        used={row.total_used}
                        className="font-medium"
                      />
                    ) : (
                      <div
                        className="mx-auto w-28 rounded-md border bg-muted/50 px-1.5 py-1 text-xs font-medium tabular-nums"
                        title="Часы из учебного плана"
                      >
                        {row.total_plan}
                      </div>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <div className="px-2 py-1 text-xs text-muted-foreground">
          В каждой ячейке: слева — план из рабочей программы, справа — выставлено в занятиях КТП.
          Рамкой обведено расхождение: жёлтая — превышение плана, голубая — недобор (выставлено
          меньше плана).
        </div>
      </div>
    )
  }

  const hoursMismatches = plan.hours_mismatches ?? []

  return (
    <div className="space-y-6">
      <div>
        <Button variant="ghost" size="sm" asChild className="mb-2">
          <Link to="/calendar-plans">
            <ArrowLeft className="h-4 w-4" />К списку КТП
          </Link>
        </Button>
        <h1 className="text-3xl font-bold tracking-tight">
          {plan.discipline_code ? `${plan.discipline_code} ` : ''}
          {plan.discipline_name}
        </h1>
        <p className="mt-1 text-muted-foreground">
          {plan.course} курс · семестры {(plan.semesters ?? []).join(', ')}
          {plan.group_name ? ` · группа ${plan.group_name}` : ''}
          {plan.academic_year ? ` · ${plan.academic_year} учебный год` : ''}
        </p>
      </div>
      <div className="space-y-2">
        <div className="flex flex-wrap gap-2">
          <Button
            onClick={onGenerate}
            disabled={generateMutation.isPending || hoursMismatches.length > 0}
          >
            <FileText className="h-4 w-4" />
            Сформировать DOCX и PDF
          </Button>
          {plan.has_docx ? (
            <Button
              variant="outline"
              onClick={() => void download('docx')}
              aria-label="Скачать DOCX календарно-тематического плана"
            >
              <Download className="h-4 w-4" />
              DOCX
            </Button>
          ) : null}
          {plan.has_pdf ? (
            <Button
              variant="outline"
              onClick={() => void download('pdf')}
              aria-label="Скачать PDF календарно-тематического плана"
            >
              <Download className="h-4 w-4" />
              PDF
            </Button>
          ) : null}
          {plan.has_pdf ? (
            <Button
              variant="outline"
              onClick={() => void calendarPlansApi.openInNewTab(calendarPlanId, 'pdf')}
              aria-label="Просмотреть PDF календарно-тематического плана"
            >
              <Eye className="h-4 w-4" />
              Просмотр
            </Button>
          ) : null}
        </div>
        {hoursMismatches.length > 0 ? (
          <p className="text-xs text-muted-foreground">
            Сформировать КТП нельзя, пока выставленные часы не совпадут с планом:{' '}
            {hoursMismatches.join('; ')}
          </p>
        ) : null}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="min-w-0 rounded-lg border bg-muted p-2 sm:p-4">
          <h3 className="text-sm font-bold uppercase tracking-wide text-foreground">Дисциплина</h3>
          <dl className="mt-3 space-y-3">
            <div className="space-y-1 sm:flex sm:items-baseline sm:justify-between sm:gap-3 sm:space-y-0">
              <dt className="break-words text-[10px] uppercase tracking-wide text-muted-foreground sm:text-xs">
                Код
              </dt>
              <dd className="text-sm font-medium sm:text-right">{plan.discipline_code ?? '—'}</dd>
            </div>
            <div className="space-y-1 sm:flex sm:items-baseline sm:justify-between sm:gap-3 sm:space-y-0">
              <dt className="break-words text-[10px] uppercase tracking-wide text-muted-foreground sm:text-xs">
                Название
              </dt>
              <dd className="text-sm font-medium sm:text-right">{plan.discipline_name}</dd>
            </div>
          </dl>
        </div>
        <div className="min-w-0 rounded-lg border bg-muted p-2 sm:p-4">
          <h3 className="text-sm font-bold uppercase tracking-wide text-foreground">
            Специальность
          </h3>
          <dl className="mt-3 space-y-3">
            <div className="space-y-1 sm:flex sm:items-baseline sm:justify-between sm:gap-3 sm:space-y-0">
              <dt className="break-words text-[10px] uppercase tracking-wide text-muted-foreground sm:text-xs">
                Код
              </dt>
              <dd className="text-sm font-medium sm:text-right">{plan.specialty_code ?? '—'}</dd>
            </div>
            <div className="space-y-1 sm:flex sm:items-baseline sm:justify-between sm:gap-3 sm:space-y-0">
              <dt className="break-words text-[10px] uppercase tracking-wide text-muted-foreground sm:text-xs">
                Название
              </dt>
              <dd className="text-sm font-medium sm:text-right">{plan.specialty_name ?? '—'}</dd>
            </div>
          </dl>
        </div>
      </div>

      <div className="rounded-md border p-4">
        <div className="text-sm font-bold uppercase tracking-wide">Подписи</div>
        <p className="mt-1 text-xs text-muted-foreground">
          Можно редактировать вручную; кнопка возврата подставляет значение по связи из рабочей
          программы.
        </p>
        <div className="mt-3 divide-y">
          {[
            {
              label: 'Составитель',
              key: 'teacher',
              value: title.teacher,
              linked: plan.linked_teacher_name,
              reset: 'reset_teacher' as const,
              field: 'teacher_name' as const,
            },
            {
              label: 'Зам. директора по УР',
              key: 'deputy',
              value: title.deputy,
              linked: plan.linked_deputy_director_name,
              reset: 'reset_deputy' as const,
              field: 'deputy_director_name' as const,
            },
            {
              label: 'Председатель ЦМК',
              key: 'cmkChair',
              value: title.cmkChair,
              linked: plan.linked_cmk_chair_name,
              reset: 'reset_cmk' as const,
              field: 'cmk_chair_name' as const,
            },
          ].map((item) => {
            const canRefresh =
              (item.value ?? '').trim() !== (item.linked ?? '').trim() &&
              (item.linked ?? '').length > 0
            return (
              <div
                key={item.key}
                className="flex flex-col gap-1 px-2 py-3 text-sm first:pt-0 sm:flex-row sm:items-center sm:justify-between sm:gap-4"
              >
                <span className="text-muted-foreground">{item.label}</span>
                <div className="flex items-center gap-2">
                  {canRefresh ? (
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 shrink-0"
                      aria-label={`Обновить: ${item.label}`}
                      title="Обновить из связанного источника"
                      onClick={() => {
                        saveTitle({ [item.reset]: true }).catch((error) =>
                          onError(error, 'Не удалось обновить подпись'),
                        )
                      }}
                    >
                      <RefreshCw className="h-4 w-4" />
                    </Button>
                  ) : null}
                  <Input
                    value={item.value}
                    onChange={(e) => {
                      const next = { ...title, [item.key]: e.target.value }
                      setTitle(next)
                    }}
                    onBlur={() => {
                      // Сохраняем, если значение отличается от сохранённого в КТП
                      // (совпадение с источником — не повод пропускать сохранение).
                      const stored = plan[item.field] ?? ''
                      if ((item.value ?? '').trim() === stored.trim()) {
                        return
                      }
                      saveTitle({ [item.field]: item.value || null }).catch((error) =>
                        onError(error, 'Не удалось сохранить подпись'),
                      )
                    }}
                    placeholder={item.linked ?? 'Не указано'}
                    aria-label={item.label}
                    className="h-9 w-full text-right font-bold placeholder:font-normal sm:w-80"
                  />
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {hoursTable(plan.hours_table)}

      <div className="rounded-md border p-4 space-y-4">
        <div>
          <div className="text-sm font-medium">Занятия</div>
          <div className="text-xs text-muted-foreground">
            Изменения сохраняются автоматически. Разделы и темы заданы рабочей программой и
            редактируются только в ней. Часы занятия не могут превышать часы, заданные в РП.
          </div>
        </div>

        {groups.map((sem) => (
          <div key={sem.key} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-muted/40 px-3 py-2">
              <span className="text-sm font-semibold">{sem.title}</span>
            </div>
            <div className="rounded-md border">
              <table className="w-full text-sm table-fixed">
                <thead>
                  <tr className="border-b bg-muted/30 text-left text-muted-foreground">
                    <th className="p-2 w-16">Номер</th>
                    <th className="p-2 w-[22%]">Тема занятия</th>
                    <th className="p-2 w-16">Часы</th>
                    <th className="p-2 w-[22%]">Цель занятия</th>
                    <th className="p-2 w-[12%]">Тип занятия</th>
                    <th className="p-2 w-[15%]">Вид занятия</th>
                    <th className="p-2 w-[18%]">Домашняя работа</th>
                    <th className="p-2 w-12"></th>
                  </tr>
                </thead>
                <tbody>
                  {sem.sections.map((section) => {
                    const sectionStatus = section.sectionId
                      ? sectionHoursStatus.get(section.sectionId)
                      : undefined
                    return (
                      <Fragment key={`section-${section.key}`}>
                        <tr
                          className={cn(
                            'border-b bg-muted/20',
                            sectionStatus?.exceeded && 'bg-amber-100/60 dark:bg-amber-950/30',
                            !sectionStatus?.exceeded &&
                              sectionStatus?.underfilled &&
                              'bg-sky-100/60 dark:bg-sky-950/30',
                          )}
                        >
                          <td colSpan={8} className="p-2">
                            <div className="flex flex-col gap-1">
                              <span className="text-sm font-semibold">
                                Раздел
                                {section.number !== null ? ` ${section.number}` : ''}.{' '}
                                {section.title}
                                {section.hoursText &&
                                (!sectionStatus || sectionStatus.cells.length === 0) ? (
                                  <span className="ml-2 text-xs font-normal text-muted-foreground">
                                    ({section.hoursText})
                                  </span>
                                ) : null}
                              </span>
                              {sectionStatus && sectionStatus.cells.length > 0 ? (
                                <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                                  {sectionStatus.cells.map((cell) => (
                                    <span
                                      key={cell.source}
                                      className="flex items-center gap-1 text-[11px] font-medium text-muted-foreground"
                                      title={`${cell.label}: по плану ${cell.plan} ч, выставлено ${cell.used} ч`}
                                    >
                                      {cell.label}
                                      <HoursPair plan={cell.plan} used={cell.used} />
                                    </span>
                                  ))}
                                </div>
                              ) : null}
                            </div>
                          </td>
                        </tr>
                        {section.themes.map((theme) => {
                          const status = theme.themeId
                            ? themeHoursStatus.get(theme.themeId)
                            : undefined
                          return (
                            <Fragment key={`theme-${theme.key}`}>
                              <tr
                                className={cn(
                                  'border-b bg-muted/10',
                                  status?.exceeded && 'bg-amber-100/60 dark:bg-amber-950/30',
                                  !status?.exceeded &&
                                    status?.underfilled &&
                                    'bg-sky-100/60 dark:bg-sky-950/30',
                                )}
                              >
                                <td colSpan={8} className="p-2">
                                  <div className="flex flex-wrap items-center justify-between gap-2">
                                    <div className="flex flex-col gap-1">
                                      <span className="text-xs font-medium text-muted-foreground">
                                        Тема
                                        {theme.number !== null ? ` ${theme.number}` : ''}.{' '}
                                        {theme.title}
                                        {theme.hoursText &&
                                        (!status || status.cells.length === 0) ? (
                                          <span className="ml-2 font-normal">
                                            ({theme.hoursText})
                                          </span>
                                        ) : null}
                                      </span>
                                      {status && status.cells.length > 0 ? (
                                        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                                          {status.cells.map((cell) => (
                                            <span
                                              key={cell.source}
                                              className="flex items-center gap-1 text-[11px] font-medium text-muted-foreground"
                                              title={`${cell.label}: по плану ${cell.plan} ч, выставлено ${cell.used} ч`}
                                            >
                                              {cell.label}
                                              <HoursPair plan={cell.plan} used={cell.used} />
                                            </span>
                                          ))}
                                        </div>
                                      ) : null}
                                    </div>
                                    <Button
                                      size="sm"
                                      variant="ghost"
                                      disabled={createLessonMutation.isPending}
                                      aria-label="Добавить занятие в тему"
                                      onClick={() => onAddLesson(theme)}
                                    >
                                      <Plus className="h-4 w-4" />
                                      Добавить занятие
                                    </Button>
                                  </div>
                                </td>
                              </tr>
                              {theme.lessons.map((row, lessonIndex) => (
                                <tr key={row.id} className="border-b last:border-b-0 align-top">
                                  <td className="p-2 text-xs">
                                    {row.locked ? (
                                      <div className="text-center text-muted-foreground tabular-nums">
                                        {row.number}
                                      </div>
                                    ) : (
                                      <div className="flex flex-col items-center gap-0.5 text-xs">
                                        <button
                                          type="button"
                                          className="text-muted-foreground hover:text-foreground disabled:opacity-30"
                                          aria-label="Занятие выше"
                                          title="Переместить занятие выше"
                                          disabled={
                                            moveLessonMutation.isPending || lessonIndex === 0
                                          }
                                          onClick={() => onMove(row, 'up')}
                                        >
                                          <ChevronUp className="h-4 w-4" />
                                        </button>
                                        <span className="text-muted-foreground tabular-nums">
                                          {row.number}
                                        </span>
                                        <button
                                          type="button"
                                          className="text-muted-foreground hover:text-foreground disabled:opacity-30"
                                          aria-label="Занятие ниже"
                                          title="Переместить занятие ниже"
                                          disabled={
                                            moveLessonMutation.isPending ||
                                            lessonIndex === theme.lessons.length - 1
                                          }
                                          onClick={() => onMove(row, 'down')}
                                        >
                                          <ChevronDown className="h-4 w-4" />
                                        </button>
                                      </div>
                                    )}
                                  </td>
                                  <td className="p-1.5">
                                    <Textarea
                                      rows={1}
                                      className="text-xs"
                                      value={row.themeTitle}
                                      onChange={(e) =>
                                        patchLesson(row, { themeTitle: e.target.value })
                                      }
                                    />
                                  </td>
                                  <td className="p-1.5 text-xs">
                                    {row.locked ? (
                                      <div className="px-1 text-center tabular-nums">
                                        {row.hours}
                                      </div>
                                    ) : (
                                      <Input
                                        type="number"
                                        min={1}
                                        className="w-full min-w-0 px-1.5 text-xs"
                                        value={row.hours}
                                        onChange={(e) =>
                                          patchLesson(row, {
                                            hours: Math.max(1, Number(e.target.value) || 1),
                                          })
                                        }
                                      />
                                    )}
                                  </td>
                                  <td className="p-1.5">
                                    {(() => {
                                      const kind = kindMap.get(row.lessonKind)
                                      const typeConfig =
                                        kind?.lesson_types.find((t) => t.name === row.lessonType) ??
                                        kind?.lesson_types[0]
                                      const template = typeConfig?.goal_template ?? null
                                      if (!template) return null
                                      return (
                                        <GoalTemplateEditor
                                          template={template}
                                          data={row.goalData}
                                          onChange={(next) => patchLesson(row, { goalData: next })}
                                        />
                                      )
                                    })()}
                                  </td>
                                  <td className="p-1.5 text-muted-foreground">
                                    {(() => {
                                      const kind = kindMap.get(row.lessonKind)
                                      const types = kind?.lesson_types ?? []
                                      if (types.length <= 1) {
                                        return (
                                          <div className="w-full text-center text-xs">
                                            {row.lessonType || types[0]?.name || '—'}
                                          </div>
                                        )
                                      }
                                      return (
                                        <LessonSelect
                                          value={
                                            types.some((t) => t.name === row.lessonType)
                                              ? row.lessonType
                                              : (types[0]?.name ?? '')
                                          }
                                          options={types.map((t) => ({
                                            value: t.name,
                                            label: t.name,
                                          }))}
                                          onChange={(value) => onTypeChange(row, value)}
                                        />
                                      )
                                    })()}
                                  </td>
                                  <td className="p-1.5">
                                    {row.locked ? (
                                      <div className="w-full text-center text-xs font-medium">
                                        {kindMap.get(row.lessonKind)?.name ?? row.lessonKind}
                                      </div>
                                    ) : (
                                      <LessonSelect
                                        value={row.lessonKind}
                                        options={kinds
                                          .filter(
                                            (k) =>
                                              row.availableKinds.includes(k.code) ||
                                              k.code === row.lessonKind,
                                          )
                                          .map((k) => ({ value: k.code, label: k.name }))}
                                        onChange={(value) => onKindChange(row, value)}
                                      />
                                    )}
                                  </td>
                                  <td className="p-1.5">
                                    <Textarea
                                      rows={1}
                                      className="text-xs"
                                      value={row.homework}
                                      onChange={(e) =>
                                        patchLesson(row, { homework: e.target.value })
                                      }
                                    />
                                  </td>
                                  <td className="p-1.5">
                                    {row.locked ? null : (
                                      <div className="flex flex-col items-center gap-1">
                                        <Button
                                          type="button"
                                          size="icon"
                                          variant="ghost"
                                          className="h-7 w-7"
                                          aria-label="Разбить занятие на две строки"
                                          title="Разбить занятие на две строки"
                                          disabled={
                                            deleteLessonMutation.isPending ||
                                            splitLessonMutation.isPending ||
                                            row.hours < 2
                                          }
                                          onClick={() => {
                                            setSplitTarget(row)
                                            setSplitHours('1')
                                          }}
                                        >
                                          <Scissors className="h-4 w-4" />
                                        </Button>
                                        <Button
                                          type="button"
                                          size="icon"
                                          variant="ghost"
                                          className="h-7 w-7"
                                          aria-label="Удалить занятие"
                                          title="Удалить занятие"
                                          disabled={
                                            deleteLessonMutation.isPending ||
                                            splitLessonMutation.isPending
                                          }
                                          onClick={() => onDelete(row)}
                                        >
                                          <Trash2 className="h-4 w-4" />
                                        </Button>
                                      </div>
                                    )}
                                  </td>
                                </tr>
                              ))}
                            </Fragment>
                          )
                        })}
                      </Fragment>
                    )
                  })}
                  {(() => {
                    // Блок курсового проектирования: после всех разделов,
                    // перед промежуточной аттестацией. Часы — план/выставлено
                    // из сводной таблицы, занятия редактируются как обычные.
                    const cpHoursRow = plan?.hours_table.find(
                      (r) => r.source === 'course_project_hours',
                    )
                    const cpCell = cpHoursRow?.cells.find((c) => c.semester === sem.semester)
                    const cpPlan = cpCell?.plan ?? 0
                    const cpUsed = cpCell?.used ?? 0
                    if (sem.courseProject.length === 0 && cpPlan <= 0) return null
                    return (
                      <Fragment key={`cp-${sem.key}`}>
                        <tr
                          className={cn(
                            'border-b bg-muted/10',
                            cpUsed > cpPlan && 'bg-amber-100/60 dark:bg-amber-950/30',
                            cpUsed < cpPlan && cpPlan > 0 && 'bg-sky-100/60 dark:bg-sky-950/30',
                          )}
                        >
                          <td colSpan={8} className="p-2">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="text-xs font-medium text-muted-foreground">
                                {cpHoursRow?.label ?? 'Курсовое проектирование'}
                                <span className="ml-2 inline-flex items-center gap-1 align-middle">
                                  <HoursPair plan={cpPlan} used={cpUsed} />
                                </span>
                              </span>
                              <Button
                                size="sm"
                                variant="ghost"
                                disabled={createLessonMutation.isPending}
                                aria-label="Добавить занятие в курсовое проектирование"
                                onClick={() => onAddCourseProject(sem)}
                              >
                                <Plus className="h-4 w-4" />
                                Добавить занятие
                              </Button>
                            </div>
                          </td>
                        </tr>
                        {sem.courseProject.map((row, cpIndex) => {
                          const kind = kindMap.get(row.lessonKind)
                          const typeConfig =
                            kind?.lesson_types.find((t) => t.name === row.lessonType) ??
                            kind?.lesson_types[0]
                          return (
                            <tr key={row.id} className="border-b last:border-b-0 align-top">
                              <td className="p-2 text-xs">
                                <div className="flex flex-col items-center gap-0.5 text-xs">
                                  <button
                                    type="button"
                                    className="text-muted-foreground hover:text-foreground disabled:opacity-30"
                                    aria-label="Занятие выше"
                                    title="Переместить занятие выше"
                                    disabled={moveLessonMutation.isPending || cpIndex === 0}
                                    onClick={() => onMove(row, 'up')}
                                  >
                                    <ChevronUp className="h-4 w-4" />
                                  </button>
                                  <span className="text-muted-foreground tabular-nums">
                                    {row.number}
                                  </span>
                                  <button
                                    type="button"
                                    className="text-muted-foreground hover:text-foreground disabled:opacity-30"
                                    aria-label="Занятие ниже"
                                    title="Переместить занятие ниже"
                                    disabled={
                                      moveLessonMutation.isPending ||
                                      cpIndex === sem.courseProject.length - 1
                                    }
                                    onClick={() => onMove(row, 'down')}
                                  >
                                    <ChevronDown className="h-4 w-4" />
                                  </button>
                                </div>
                              </td>
                              <td className="p-1.5">
                                <Textarea
                                  rows={1}
                                  className="text-xs"
                                  value={row.themeTitle}
                                  onChange={(e) => patchLesson(row, { themeTitle: e.target.value })}
                                />
                              </td>
                              <td className="p-1.5 text-xs">
                                <Input
                                  type="number"
                                  min={1}
                                  className="w-full min-w-0 px-1.5 text-xs"
                                  value={row.hours}
                                  onChange={(e) =>
                                    patchLesson(row, {
                                      hours: Math.max(1, Number(e.target.value) || 1),
                                    })
                                  }
                                />
                              </td>
                              <td className="p-1.5">
                                {typeConfig?.goal_template ? (
                                  <GoalTemplateEditor
                                    template={typeConfig.goal_template}
                                    data={row.goalData}
                                    onChange={(next) => patchLesson(row, { goalData: next })}
                                  />
                                ) : null}
                              </td>
                              <td className="p-1.5 text-muted-foreground">
                                <div className="w-full text-center text-xs">
                                  {row.lessonType || '—'}
                                </div>
                              </td>
                              <td className="p-1.5">
                                <div className="w-full text-center text-xs font-medium">
                                  {kindMap.get(row.lessonKind)?.name ?? row.lessonKind}
                                </div>
                              </td>
                              <td className="p-1.5">
                                <Textarea
                                  rows={1}
                                  className="text-xs"
                                  value={row.homework}
                                  onChange={(e) => patchLesson(row, { homework: e.target.value })}
                                />
                              </td>
                              <td className="p-1.5">
                                <div className="flex flex-col items-center gap-1">
                                  <Button
                                    type="button"
                                    size="icon"
                                    variant="ghost"
                                    className="h-7 w-7"
                                    aria-label="Разбить занятие на две строки"
                                    title="Разбить занятие на две строки"
                                    disabled={
                                      deleteLessonMutation.isPending ||
                                      splitLessonMutation.isPending ||
                                      row.hours < 2
                                    }
                                    onClick={() => {
                                      setSplitTarget(row)
                                      setSplitHours('1')
                                    }}
                                  >
                                    <Scissors className="h-4 w-4" />
                                  </Button>
                                  <Button
                                    type="button"
                                    size="icon"
                                    variant="ghost"
                                    className="h-7 w-7"
                                    aria-label="Удалить занятие"
                                    title="Удалить занятие"
                                    disabled={
                                      deleteLessonMutation.isPending ||
                                      splitLessonMutation.isPending
                                    }
                                    onClick={() => onDelete(row)}
                                  >
                                    <Trash2 className="h-4 w-4" />
                                  </Button>
                                </div>
                              </td>
                            </tr>
                          )
                        })}
                      </Fragment>
                    )
                  })()}

                  {sem.attestation.length > 0 ? (
                    <Fragment key={`attest-${sem.key}`}>
                      <tr className="border-b bg-muted/20">
                        <td colSpan={8} className="p-2 text-sm font-semibold">
                          Промежуточная аттестация
                          <span className="ml-2 text-xs font-normal text-muted-foreground">
                            (занятия задаются учебным планом; редактируются название, тип и цель)
                          </span>
                        </td>
                      </tr>
                      {sem.attestation.map((row) => (
                        <tr key={row.id} className="border-b last:border-b-0 align-top">
                          <td className="p-2 text-xs text-muted-foreground tabular-nums">
                            {row.number}
                          </td>
                          <td className="p-1.5">
                            <Textarea
                              rows={1}
                              className="text-xs"
                              value={row.themeTitle}
                              onChange={(e) => patchLesson(row, { themeTitle: e.target.value })}
                            />
                          </td>
                          <td className="p-1.5 text-center text-xs tabular-nums">{row.hours}</td>
                          <td className="p-1.5">
                            {(() => {
                              const kind = kindMap.get(row.lessonKind)
                              const typeConfig =
                                kind?.lesson_types.find((t) => t.name === row.lessonType) ??
                                kind?.lesson_types[0]
                              const template = typeConfig?.goal_template ?? null
                              if (!template) return null
                              return (
                                <GoalTemplateEditor
                                  template={template}
                                  data={row.goalData}
                                  onChange={(next) => patchLesson(row, { goalData: next })}
                                />
                              )
                            })()}
                          </td>
                          <td className="p-1.5 text-muted-foreground">
                            {(() => {
                              const kind = kindMap.get(row.lessonKind)
                              const types = kind?.lesson_types ?? []
                              if (types.length <= 1) {
                                return (
                                  <div className="w-full text-center text-xs">
                                    {row.lessonType || types[0]?.name || '—'}
                                  </div>
                                )
                              }
                              return (
                                <LessonSelect
                                  value={
                                    types.some((t) => t.name === row.lessonType)
                                      ? row.lessonType
                                      : (types[0]?.name ?? '')
                                  }
                                  options={types.map((t) => ({ value: t.name, label: t.name }))}
                                  onChange={(value) => onTypeChange(row, value)}
                                />
                              )
                            })()}
                          </td>
                          <td className="p-1.5">
                            <div className="w-full text-center text-xs font-medium">
                              {/* Аттестация без вида (экзамен, «Другое») — только отображается. */}
                              {kindMap.get(row.lessonKind)?.name ??
                                (row.lessonKind || (row.locked ? row.themeTitle : ''))}
                            </div>
                          </td>
                          <td className="p-1.5"></td>
                          <td className="p-1.5"></td>
                        </tr>
                      ))}
                    </Fragment>
                  ) : null}
                </tbody>
              </table>
            </div>
          </div>
        ))}

        {groups.length === 0 ? (
          <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
            Занятий пока нет
          </div>
        ) : null}
      </div>

      <Dialog open={splitTarget !== null} onOpenChange={(open) => !open && setSplitTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Разбить занятие на две строки</DialogTitle>
          </DialogHeader>
          <p className="text-sm text-muted-foreground">
            Сколько часов выделить в новую строку? У текущего занятия {splitTarget?.hours ?? 0} ч —
            останется {(splitTarget?.hours ?? 0) - (Number(splitHours) || 0)} ч.
          </p>
          <Input
            type="number"
            min={1}
            max={(splitTarget?.hours ?? 2) - 1}
            value={splitHours}
            onChange={(e) => setSplitHours(e.target.value)}
            aria-label="Часы для новой строки"
          />
          <DialogFooter>
            <Button variant="outline" onClick={() => setSplitTarget(null)}>
              Отмена
            </Button>
            <Button onClick={onSplit} disabled={splitLessonMutation.isPending}>
              Разбить
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
