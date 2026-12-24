import { useEffect, useState } from 'react'
import { Plus, Save, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  useCalendarPlanSettingsQuery,
  useUpdateCalendarPlanSettingsMutation,
} from '@/entities/calendarPlan/hooks'
import type { LessonKindConfig, LessonTypeConfig } from '@/entities/calendarPlan/types'
import { GoalTemplateBuilder } from '@/entities/calendarPlan/ui/GoalTemplateBuilder'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Spinner } from '@/shared/ui/spinner'
import { Switch } from '@/shared/ui/switch'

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
    hour_sources: [],
    numbered: false,
    lesson_types: [{ name: '', goal_template: null }],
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

  const updateType = (
    kindIndex: number,
    typeIndex: number,
    patch: Partial<LessonTypeConfig>,
  ) => {
    setKinds((prev) =>
      prev.map((k, i) => {
        if (i !== kindIndex) return k
        return {
          ...k,
          lesson_types: k.lesson_types.map((t, ti) =>
            ti === typeIndex ? { ...t, ...patch } : t,
          ),
        }
      }),
    )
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
          // Ключ по индексу: смена кода не должна пересоздавать карточку
          // (иначе сбрасывается фокус ввода).
          <div key={index} className="rounded-md border p-4 space-y-3">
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
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">
                  Типы занятия (минимум один; у каждого — свой шаблон цели)
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() =>
                    updateKind(index, {
                      lesson_types: [
                        ...kind.lesson_types,
                        { name: '', goal_template: null },
                      ],
                    })
                  }
                >
                  <Plus className="mr-1 h-4 w-4" />
                  Добавить тип
                </Button>
              </div>
              {kind.lesson_types.map((type, typeIndex) => (
                <div key={typeIndex} className="rounded-md border p-3 space-y-3">
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-muted-foreground">Тип занятия</span>
                    <Input
                      value={type.name}
                      placeholder="Например: Теоретическое занятие"
                      onChange={(e) =>
                        updateType(index, typeIndex, { name: e.target.value })
                      }
                      className="flex-1"
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 shrink-0"
                      disabled={kind.lesson_types.length <= 1}
                      aria-label="Удалить тип занятия"
                      onClick={() =>
                        updateKind(index, {
                          lesson_types: kind.lesson_types.filter(
                            (_, i) => i !== typeIndex,
                          ),
                        })
                      }
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                  <div className="space-y-1">
                    <span className="text-xs text-muted-foreground">
                      Шаблон цели (базовый текст + поля заполнения и варианты; заполняется на
                      странице КТП)
                    </span>
                    <div className="rounded-md border p-3">
                      <GoalTemplateBuilder
                        template={type.goal_template ?? { paragraphs: [[]] }}
                        onChange={(next) =>
                          updateType(index, typeIndex, {
                            goal_template: next.paragraphs.some((p) => p.length > 0)
                              ? next
                              : null,
                          })
                        }
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <label className="flex items-center gap-2 text-sm">
              <Switch
                checked={kind.numbered}
                onCheckedChange={(v) => updateKind(index, { numbered: v })}
              />
              <span>
                {`Автоматическая нумерация вида занятия (например «${kind.name || 'Практическая работа'} №1»)`}
              </span>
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
          </div>
        ))}
      </div>
    </div>
  )
}
