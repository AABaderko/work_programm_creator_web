import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Download, Eye, FileText } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { calendarPlansApi } from '@/entities/calendarPlan/api'
import type {
  CalendarPlanDetail,
  LessonPartialPayload,
  SemesterHoursRow,
} from '@/entities/calendarPlan/types'
import {
  useCalendarPlanQuery,
  useCalendarPlanSettingsQuery,
  useGenerateCalendarPlanMutation,
  useUpdateCalendarPlanLessonMutation,
  useUpdateCalendarPlanMutation,
} from '@/entities/calendarPlan/hooks'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Spinner } from '@/shared/ui/spinner'
import { Textarea } from '@/shared/ui/textarea'

const SEMESTER_HOUR_COLUMNS: { key: keyof SemesterHoursRow; label: string }[] = [
  { key: 'lecture_hours', label: 'Лекции' },
  { key: 'practice_hours', label: 'Практические' },
  { key: 'lab_hours', label: 'Лабораторные' },
  { key: 'self_study_hours', label: 'Самост. работа' },
  { key: 'consultation_hours', label: 'Консультации' },
  { key: 'course_project_hours', label: 'Курсовой проект' },
  { key: 'individual_hours', label: 'Индивидуальные' },
  { key: 'seminar_hours', label: 'Семинары' },
  { key: 'total_hours', label: 'Всего' },
]

interface LessonRow {
  id: string
  number: number
  themeTitle: string
  hours: number
  goal: string
  lessonType: string
  lessonKind: string
  homework: string
  semester: number | null
  sourceThemeId: string | null
  rpSectionTitle: string | null
  rpThemeTitle: string | null
}

interface ThemeGroup {
  key: string
  title: string
  lessons: LessonRow[]
}

interface SectionGroup {
  key: string
  title: string
  themes: ThemeGroup[]
}

interface SemesterGroup {
  key: string
  title: string
  sections: SectionGroup[]
  usedHours: number
  totalHours: number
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
      goal: lesson.goal ?? '',
      lessonType: lesson.lesson_type,
      lessonKind: lesson.lesson_kind,
      homework: lesson.homework ?? '',
      semester: lesson.semester,
      sourceThemeId: lesson.source_theme_id,
      rpSectionTitle: lesson.rp_section_title,
      rpThemeTitle: lesson.rp_theme_title,
    }
    const list = bySemester.get(sem) ?? []
    list.push(row)
    bySemester.set(sem, list)
  }

  return (detail.semesters ?? [...bySemester.keys()])
    .filter((sem) => bySemester.has(sem))
    .map((sem) => {
      const rows = bySemester.get(sem) ?? []
      const bySection = new Map<string, LessonRow[]>()
      for (const row of rows) {
        const key = row.rpSectionTitle ?? ''
        const list = bySection.get(key) ?? []
        list.push(row)
        bySection.set(key, list)
      }
      const limits = detail.semester_hours.find((h) => h.semester === sem)
      const usage = detail.hours_usage.find((h) => h.semester === sem)
      return {
        key: `sem-${sem}`,
        title: `Семестр ${sem}`,
        usedHours: usage?.total_hours ?? hoursUsed(rows),
        totalHours: limits?.total_hours ?? 0,
        sections: [...bySection.entries()].map(([sectionTitle, sectionRows]) => ({
          key: sectionTitle || 'no-section',
          title: sectionTitle || 'Без раздела',
          themes: [...new Map(sectionRows.map((r) => [r.rpThemeTitle ?? '', r])).keys()].map(
            (themeTitle) => ({
              key: themeTitle || 'no-theme',
              title: themeTitle || sectionRows[0]?.themeTitle || 'Тема',
              lessons: sectionRows.filter((r) => (r.rpThemeTitle ?? '') === themeTitle),
            }),
          ),
        })),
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

  useEffect(() => {
    if (!plan) return
    setTitle({
      teacher: plan.teacher_name ?? '',
      deputy: plan.deputy_director_name ?? '',
      cmkChair: plan.cmk_chair_name ?? '',
    })
    setGroups(buildGroups(plan))
  }, [plan])

  const saveLessonDebounced = useCallback(
    (lessonId: string, payload: LessonPartialPayload) => {
      const timerKey = `t:${lessonId}`
      const existing = pendingRef.current.get(timerKey)
      const run = () => {
        pendingRef.current.delete(timerKey)
        updateLessonMutation.mutateAsync({ lessonId, payload }).catch((error) => {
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
    setGroups((prev) =>
      prev.map((sem) => ({
        ...sem,
        sections: sem.sections.map((section) => ({
          ...section,
          themes: section.themes.map((theme) => ({
            ...theme,
            lessons: theme.lessons.map((l) => (l.id === row.id ? { ...l, ...patch } : l)),
          })),
        })),
      })),
    )
    saveLessonDebounced(row.id, {
      theme_title: patch.themeTitle,
      hours: patch.hours,
      goal: patch.goal,
      homework: patch.homework,
      lesson_kind: patch.lessonKind,
    })
  }

  const onKindChange = (row: LessonRow, code: string) => {
    const kind = kindMap.get(code)
    patchLesson(row, {
      lessonKind: code,
      lessonType: kind?.lesson_type ?? '',
    })
  }

  const saveTitle = async () => {
    try {
      await updateTitleMutation.mutateAsync({
        teacher_name: title.teacher || null,
        deputy_director_name: title.deputy || null,
        cmk_chair_name: title.cmkChair || null,
      })
      toast.success('Титульные данные сохранены')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить титульные данные'))
    }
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

  const semestersTable = (rows: SemesterHoursRow[], label: string) => (
    <div className="overflow-x-auto rounded-md border">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b bg-muted/40 text-left text-muted-foreground">
            <th className="p-2">Семестр</th>
            {SEMESTER_HOUR_COLUMNS.map((col) => (
              <th key={col.key} className="p-2 text-right">
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.semester} className="border-b last:border-b-0">
              <td className="p-2 font-medium">{row.semester}</td>
              {SEMESTER_HOUR_COLUMNS.map((col) => (
                <td key={col.key} className="p-2 text-right tabular-nums">
                  {String(row[col.key] ?? 0)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="px-2 py-1 text-xs text-muted-foreground">{label}</div>
    </div>
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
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
          <Button variant="outline" onClick={() => void download('docx')} disabled={!plan.has_docx}>
            <Download className="h-4 w-4" />
            DOCX
          </Button>
          <Button variant="outline" onClick={() => void download('pdf')} disabled={!plan.has_pdf}>
            <Download className="h-4 w-4" />
            PDF
          </Button>
          {plan.has_pdf ? (
            <Button
              variant="outline"
              onClick={() => void calendarPlansApi.openInNewTab(calendarPlanId, 'pdf')}
            >
              <Eye className="h-4 w-4" />
              Просмотр
            </Button>
          ) : null}
          {!plan.has_docx && !generateMutation.isPending ? (
            <span className="self-center text-xs text-muted-foreground">
              Файлы появятся после формирования
            </span>
          ) : null}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {semestersTable(plan.semester_hours, 'Часы по семестрам из рабочей программы')}
        {semestersTable(plan.hours_usage, 'Распределено по занятиям КТП')}
      </div>

      <div className="rounded-md border p-4 space-y-3">
        <div className="text-sm font-medium">Титульные данные</div>
        <p className="text-xs text-muted-foreground">
          Данные наследуются от рабочей программы и обновляются автоматически. Изменённые вручную
          поля (Составитель, Зам. директора по УР, Председатель ЦМК) больше не перезаписываются.
        </p>
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-3">
            <div className="text-xs font-medium text-muted-foreground uppercase">Дисциплина</div>
            <label className="block text-sm space-y-1">
              <span className="text-muted-foreground">Код и название дисциплины</span>
              <Input
                readOnly
                value={`${plan.discipline_code ?? ''} ${plan.discipline_name ?? ''}`.trim()}
              />
            </label>
            <label className="block text-sm space-y-1">
              <span className="text-muted-foreground">Код и название специальности</span>
              <Input
                readOnly
                value={`${plan.specialty_code ?? ''} ${plan.specialty_name ?? ''}`.trim()}
              />
            </label>
          </div>
          <div className="space-y-3">
            <div className="text-xs font-medium text-muted-foreground uppercase">Подписи</div>
            <label className="block text-sm space-y-1">
              <span className="text-muted-foreground">Составитель</span>
              <Input
                value={title.teacher}
                onChange={(e) => setTitle({ ...title, teacher: e.target.value })}
              />
            </label>
            <label className="block text-sm space-y-1">
              <span className="text-muted-foreground">Зам. директора по УР</span>
              <Input
                value={title.deputy}
                onChange={(e) => setTitle({ ...title, deputy: e.target.value })}
              />
            </label>
            <label className="block text-sm space-y-1">
              <span className="text-muted-foreground">Председатель ЦМК</span>
              <Input
                value={title.cmkChair}
                onChange={(e) => setTitle({ ...title, cmkChair: e.target.value })}
              />
            </label>
            <Button variant="outline" onClick={saveTitle} disabled={updateTitleMutation.isPending}>
              Сохранить титул
            </Button>
          </div>
        </div>
      </div>

      <div className="rounded-md border p-4 space-y-4">
        <div>
          <div className="text-sm font-medium">Занятия</div>
          <div className="text-xs text-muted-foreground">
            Изменения сохраняются автоматически. Часы ограничены рамками темы, раздела и семестра.
            Номер проставляется автоматически, тип занятия определяется видом.
          </div>
        </div>

        {groups.map((sem) => (
          <div key={sem.key} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-muted/40 px-3 py-2">
              <span className="text-sm font-semibold">{sem.title}</span>
              <span className="text-xs text-muted-foreground">
                Распределено {sem.usedHours} из {sem.totalHours || '—'} ч
              </span>
            </div>
            {sem.sections.map((section) => (
              <div key={section.key} className="rounded-md border">
                <div className="border-b bg-muted/20 px-3 py-2 text-sm font-medium">
                  {section.title}
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b text-left text-muted-foreground">
                        <th className="p-2 w-14">Номер</th>
                        <th className="p-2 min-w-[220px]">Тема занятия</th>
                        <th className="p-2 w-20">Часы</th>
                        <th className="p-2 min-w-[220px]">Цель занятия</th>
                        <th className="p-2 min-w-[140px]">Тип занятия</th>
                        <th className="p-2 min-w-[180px]">Вид занятия</th>
                        <th className="p-2 min-w-[180px]">Домашняя работа</th>
                      </tr>
                    </thead>
                    <tbody>
                      {section.themes.map((theme) =>
                        theme.lessons.map((row) => (
                          <tr key={row.id} className="border-b last:border-b-0 align-top">
                            <td className="p-2 text-muted-foreground">{row.number}</td>
                            <td className="p-2">
                              <Textarea
                                rows={2}
                                value={row.themeTitle}
                                onChange={(e) => patchLesson(row, { themeTitle: e.target.value })}
                              />
                            </td>
                            <td className="p-2">
                              <Input
                                type="number"
                                min={0}
                                className="w-20"
                                value={row.hours}
                                onChange={(e) =>
                                  patchLesson(row, { hours: Number(e.target.value) })
                                }
                              />
                            </td>
                            <td className="p-2">
                              <Textarea
                                rows={2}
                                value={row.goal}
                                onChange={(e) => patchLesson(row, { goal: e.target.value })}
                              />
                            </td>
                            <td className="p-2 text-muted-foreground">{row.lessonType || '—'}</td>
                            <td className="p-2">
                              <select
                                className="h-9 w-full rounded-md border bg-background px-2"
                                value={row.lessonKind}
                                onChange={(e) => onKindChange(row, e.target.value)}
                              >
                                <option value="">Выберите...</option>
                                {kinds.map((k) => (
                                  <option key={k.code} value={k.code}>
                                    {k.name}
                                  </option>
                                ))}
                              </select>
                            </td>
                            <td className="p-2">
                              <Textarea
                                rows={2}
                                value={row.homework}
                                onChange={(e) => patchLesson(row, { homework: e.target.value })}
                              />
                            </td>
                          </tr>
                        )),
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            ))}
          </div>
        ))}

        {groups.length === 0 ? (
          <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
            Занятий пока нет
          </div>
        ) : null}
      </div>
    </div>
  )
}
