import { useEffect, useState } from 'react'
import { Plus, Save, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  useCalendarPlanSettingsQuery,
  useUpdateCalendarPlanSettingsMutation,
} from '@/entities/calendarPlan/hooks'
import type { LessonKindConfig } from '@/entities/calendarPlan/types'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Spinner } from '@/shared/ui/spinner'
import { Switch } from '@/shared/ui/switch'
import { Textarea } from '@/shared/ui/textarea'

const HOUR_SOURCE_OPTIONS = [
  { value: 'lecture_hours', label: 'Лекции (lecture_hours)' },
  { value: 'practice_hours', label: 'Практические (practice_hours)' },
  { value: 'lab_hours', label: 'Лабораторные (lab_hours)' },
  { value: 'self_study_hours', label: 'Самостоятельные (self_study_hours)' },
  { value: 'consultation_hours', label: 'Консультации (consultation_hours)' },
  { value: 'course_project_hours', label: 'Курсовой проект (course_project_hours)' },
  { value: 'individual_hours', label: 'Индивидуальные (individual_hours)' },
  { value: 'seminar_hours', label: 'Семинары (seminar_hours)' },
]

function emptyKind(): LessonKindConfig {
  return {
    code: `kind_${Date.now()}`,
    name: '',
    lesson_type: '',
    hour_sources: [],
    numbered: false,
    number_prefix: '',
    goal_template: 'Изучить тему: {{topic}}. {{fill}}',
    enabled: true,
  }
}

export default function CalendarPlanSettingsPage(): JSX.Element {
  const settingsQuery = useCalendarPlanSettingsQuery()
  const updateMutation = useUpdateCalendarPlanSettingsMutation()
  const [kinds, setKinds] = useState<LessonKindConfig[]>([])

  useEffect(() => {
    if (settingsQuery.data?.lesson_kinds) setKinds(settingsQuery.data.lesson_kinds)
  }, [settingsQuery.data?.lesson_kinds])

  const updateKind = (index: number, patch: Partial<LessonKindConfig>) => {
    setKinds((prev) => prev.map((k, i) => (i === index ? { ...k, ...patch } : k)))
  }

  const toggleSource = (index: number, source: string) => {
    setKinds((prev) =>
      prev.map((k, i) => {
        if (i !== index) return k
        const has = k.hour_sources.includes(source)
        return {
          ...k,
          hour_sources: has
            ? k.hour_sources.filter((s) => s !== source)
            : [...k.hour_sources, source],
        }
      }),
    )
  }

  const save = async () => {
    try {
      await updateMutation.mutateAsync(kinds)
      toast.success('Настройки КТП сохранены')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить настройки'))
    }
  }

  if (settingsQuery.isPending) return <Spinner label="Загрузка настроек КТП..." />
  if (settingsQuery.isError) {
    return (
      <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
        Не удалось загрузить настройки
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Настройки КТП</h1>
        <p className="mt-1 text-muted-foreground">
          Настройте виды занятий, типы, связь с видами часов дисциплины, нумерацию и шаблоны целей.
        </p>
      </div>

      <div className="flex gap-2">
        <Button variant="outline" onClick={() => setKinds((p) => [...p, emptyKind()])}>
          <Plus className="h-4 w-4" />
          Добавить вид
        </Button>
        <Button onClick={save} disabled={updateMutation.isPending}>
          <Save className="h-4 w-4" />
          Сохранить
        </Button>
      </div>

      <div className="space-y-4">
        {kinds.map((kind, index) => (
          <div key={`${kind.code}-${index}`} className="rounded-md border p-4 space-y-3">
            <div className="flex items-center justify-between gap-3">
              <div className="text-sm font-medium">Вид занятия</div>
              <div className="flex items-center gap-3">
                <label className="flex items-center gap-2 text-sm">
                  <span className="text-muted-foreground">Включён</span>
                  <Switch
                    checked={kind.enabled}
                    onCheckedChange={(v) => updateKind(index, { enabled: v })}
                  />
                </label>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  onClick={() => setKinds((p) => p.filter((_, i) => i !== index))}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <label className="text-sm space-y-1">
                <span className="text-muted-foreground">Код</span>
                <Input
                  value={kind.code}
                  onChange={(e) => updateKind(index, { code: e.target.value })}
                />
              </label>
              <label className="text-sm space-y-1">
                <span className="text-muted-foreground">Название (вид занятия)</span>
                <Input
                  value={kind.name}
                  onChange={(e) => updateKind(index, { name: e.target.value })}
                />
              </label>
              <label className="text-sm space-y-1">
                <span className="text-muted-foreground">Тип занятия</span>
                <Input
                  value={kind.lesson_type}
                  onChange={(e) => updateKind(index, { lesson_type: e.target.value })}
                />
              </label>
              <label className="text-sm space-y-1">
                <span className="text-muted-foreground">Префикс нумерации (для ПР/ЛР)</span>
                <Input
                  value={kind.number_prefix}
                  onChange={(e) => updateKind(index, { number_prefix: e.target.value })}
                  placeholder="Практическая работа №"
                />
              </label>
            </div>

            <label className="flex items-center gap-2 text-sm">
              <Switch
                checked={kind.numbered}
                onCheckedChange={(v) => updateKind(index, { numbered: v })}
              />
              <span>Автоматическая нумерация (например Практическая работа №1)</span>
            </label>

            <div className="space-y-2">
              <div className="text-sm text-muted-foreground">
                Виды часов из дисциплины/учебного плана (можно несколько)
              </div>
              <div className="flex flex-wrap gap-3">
                {HOUR_SOURCE_OPTIONS.map((opt) => (
                  <label key={opt.value} className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={kind.hour_sources.includes(opt.value)}
                      onChange={() => toggleSource(index, opt.value)}
                    />
                    <span>{opt.label}</span>
                  </label>
                ))}
              </div>
            </div>

            <label className="text-sm space-y-1 block">
              <span className="text-muted-foreground">
                Шаблон цели (используйте {'{{topic}}'} для темы и {'{{fill}}'} для заполняемой
                части)
              </span>
              <Textarea
                rows={3}
                value={kind.goal_template}
                onChange={(e) => updateKind(index, { goal_template: e.target.value })}
              />
            </label>
          </div>
        ))}
      </div>
    </div>
  )
}
