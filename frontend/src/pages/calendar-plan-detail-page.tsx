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
import { getErrorMessage } from '@/api/errors'
import { calendarPlansApi } from '@/entities/calendarPlan/api'
import type {
  CalendarPlanDetail,
  GoalData,
  HoursTableRow,
  LessonPartialPayload,
} from '@/entities/calendarPlan/types'
import { GoalTemplateEditor } from '@/entities/calendarPlan/ui/GoalTemplateEditor'
import { cn } from '@/shared/lib/utils'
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
  rpSectionTitle: string | null
  rpSectionNumber: number | null
  rpSectionHoursText: string | null
  rpThemeTitle: string | null
  rpThemeNumber: string | null
  rpThemeHoursText: string | null
}

interface SectionGroup {
  key: string
  title: string
  number: number | null
  hoursText: string | null
  themes: ThemeGroup[]
}

interface ThemeGroup {
  key: string
  title: string
  number: string | null
  hoursText: string | null
  lessons: LessonRow[]
}

interface SemesterGroup {
  key: string
  title: string
  usedHours: number
  sections: SectionGroup[]
  attestation: LessonRow[]
}

interface LessonSelectOption {
  value: string
  label: string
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
      const bySection = new Map<string, LessonRow[]>()
      for (const row of rows) {
        const key = `${row.rpSectionNumber ?? 'x'}:${row.rpSectionTitle ?? ''}`
        const list = bySection.get(key) ?? []
        list.push(row)
        bySection.set(key, list)
      }
      return {
        key: `sem-${sem}`,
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
            title: first?.rpSectionTitle || 'Без раздела',
            number: first?.rpSectionNumber ?? null,
            hoursText: first?.rpSectionHoursText ?? null,
            themes: [...byTheme.entries()].map(([, themeRows]) => {
              const themeFirst = themeRows[0]
              return {
                key: themeFirst?.rpThemeTitle || 'no-theme',
                title: themeFirst?.rpThemeTitle || 'Тема',
                number: themeFirst?.rpThemeNumber ?? null,
                hoursText: themeFirst?.rpThemeHoursText ?? null,
                lessons: themeRows,
              }
            }),
          }
        }),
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

  const saveLessonDebounced = useCallback(
    (lessonId: string) => {
      const timerKey = `t:${lessonId}`
      const existing = pendingRef.current.get(timerKey)
      const run = () => {
        pendingRef.current.delete(timerKey)
        const payload = pendingEditsRef.current.get(lessonId)
        if (!payload) return
        savedVersionRef.current.set(lessonId, editVersionRef.current.get(lessonId) ?? 0)
        updateLessonMutation
          .mutateAsync({ lessonId, payload })
          .then(() => {
            // Убираем накопленную правку, только если во время запроса
            // не появились новые (иначе их перекроет следующий автосейв).
            if (
              (editVersionRef.current.get(lessonId) ?? 0) ===
              (savedVersionRef.current.get(lessonId) ?? 0)
            ) {
              pendingEditsRef.current.delete(lessonId)
            }
          })
          .catch((error) => {
            toast.error(getErrorMessage(error, 'Не удалось сохранить занятие'))
            planQuery.refetch()
          })
      }
      if (existing !== undefined) {
        window.clearTimeout(existing)
      }
      pendingRef.current.set(timerKey, window.setTimeout(run, 700))
    },
    [updateLessonMutation, planQuery],
  )

  const patchLesson = (row: LessonRow, patch: Partial<LessonRow>) => {
    const apply = (l: LessonRow) => (l.id === row.id ? { ...l, ...patch } : l)
    setGroups((prev) =>
      prev.map((sem) => ({
        ...sem,
        attestation: sem.attestation.map(apply),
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
      a.download = `ktp-${plan?.discipline_name ?? ''}-${plan?.course ?? ''}.${kind}`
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
            {visible.map((row) => (
              <tr
                key={row.source}
                className={cn(
                  'border-b last:border-b-0',
                  row.exceeded && 'bg-amber-100/60 dark:bg-amber-950/30',
                )}
              >
                <td className="p-2 font-medium">
                  {row.label}
                  {row.exceeded ? (
                    <span className="ml-2 text-xs font-normal text-amber-700 dark:text-amber-400">
                      превышение
                    </span>
                  ) : null}
                </td>
                {row.cells.map((cell) => (
                  <td key={cell.semester} className="p-1 text-center">
                    {row.split ? (
                      <div className="mx-auto grid w-28 grid-cols-2 overflow-hidden rounded-md border text-xs">
                        <div
                          className={cn(
                            'border-r px-1.5 py-1 tabular-nums',
                            cell.used > cell.plan
                              ? 'bg-amber-200/70 font-semibold text-amber-900 dark:text-amber-200'
                              : 'bg-muted/50',
                          )}
                          title="План из рабочей программы"
                        >
                          {cell.plan}
                        </div>
                        <div
                          className={cn(
                            'px-1.5 py-1 tabular-nums',
                            cell.used > cell.plan &&
                              'font-semibold text-amber-900 dark:text-amber-200',
                          )}
                          title="Выставлено в занятиях"
                        >
                          {cell.used}
                        </div>
                      </div>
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
                    <div className="mx-auto grid w-28 grid-cols-2 overflow-hidden rounded-md border text-xs">
                      <div
                        className={cn(
                          'border-r px-1.5 py-1 tabular-nums',
                          row.total_used > row.total_plan
                            ? 'bg-amber-200/70 font-semibold text-amber-900 dark:text-amber-200'
                            : 'bg-muted/50 font-medium',
                        )}
                      >
                        {row.total_plan}
                      </div>
                      <div
                        className={cn(
                          'px-1.5 py-1 tabular-nums',
                          row.total_used > row.total_plan &&
                            'font-semibold text-amber-900 dark:text-amber-200',
                        )}
                      >
                        {row.total_used}
                      </div>
                    </div>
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
            ))}
          </tbody>
        </table>
        <div className="px-2 py-1 text-xs text-muted-foreground">
          В каждой ячейке: слева — план из рабочей программы, справа — выставлено в занятиях КТП.
          Строка выделена, если выставлено больше плана.
        </div>
      </div>
    )
  }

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
      <div className="flex flex-wrap gap-2">
        <Button onClick={onGenerate} disabled={generateMutation.isPending}>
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
                        updateTitleMutation
                          .mutateAsync({ [item.reset]: true })
                          .catch((error) => onError(error, 'Не удалось обновить подпись'))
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
                      updateTitleMutation
                        .mutateAsync({ [item.field]: item.value || null })
                        .catch((error) => onError(error, 'Не удалось сохранить подпись'))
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
                  {sem.sections.map((section) => (
                    <Fragment key={`section-${section.key}`}>
                      <tr className="border-b bg-muted/20">
                        <td colSpan={8} className="p-2 text-sm font-semibold">
                          Раздел
                          {section.number !== null ? ` ${section.number}` : ''}. {section.title}
                          {section.hoursText ? (
                            <span className="ml-2 text-xs font-normal text-muted-foreground">
                              ({section.hoursText})
                            </span>
                          ) : null}
                        </td>
                      </tr>
                      {section.themes.map((theme) => (
                        <Fragment key={`theme-${theme.key}`}>
                          <tr className="border-b bg-muted/10">
                            <td colSpan={8} className="p-2">
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <span className="text-xs font-medium text-muted-foreground">
                                  Тема
                                  {theme.number !== null ? ` ${theme.number}` : ''}. {theme.title}
                                  {theme.hoursText ? (
                                    <span className="ml-2 font-normal">({theme.hoursText})</span>
                                  ) : null}
                                </span>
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
                                      disabled={moveLessonMutation.isPending || lessonIndex === 0}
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
                                  onChange={(e) => patchLesson(row, { themeTitle: e.target.value })}
                                />
                              </td>
                              <td className="p-1.5 text-xs">
                                {row.locked ? (
                                  <div className="px-1 text-center tabular-nums">{row.hours}</div>
                                ) : (
                                  <Input
                                    type="number"
                                    min={0}
                                    className="w-full min-w-0 px-1.5 text-xs"
                                    value={row.hours}
                                    onChange={(e) =>
                                      patchLesson(row, { hours: Number(e.target.value) })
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
                                  onChange={(e) => patchLesson(row, { homework: e.target.value })}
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
                      ))}
                    </Fragment>
                  ))}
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
                              {kindMap.get(row.lessonKind)?.name ?? row.lessonKind}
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
