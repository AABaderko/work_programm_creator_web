import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  useEducationalPlansQuery,
  useEducationalPlanYearsQuery,
} from '@/entities/educationalPlan/hooks'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { programKindLabel } from '@/entities/educationalPlan/lib/program-kind'
import {
  useAvailableDisciplinesQuery,
  useCreateWorkProgramMutation,
} from '@/entities/workProgram/hooks'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Spinner } from '@/shared/ui/spinner'

interface GroupOption {
  key: string
  label: string
  plan: EducationalPlan
}

export function WorkProgramCreateForm(): JSX.Element {
  const navigate = useNavigate()
  const yearsQuery = useEducationalPlanYearsQuery()
  const createMutation = useCreateWorkProgramMutation()

  const [year, setYear] = useState('')
  const [groupKey, setGroupKey] = useState('')
  const [disciplineId, setDisciplineId] = useState('')

  const plansQuery = useEducationalPlansQuery(
    { year_begin: Number(year), limit: 200 },
    Boolean(year),
  )
  const plans = useMemo(() => plansQuery.data?.items ?? [], [plansQuery.data])

  const groupOptions = useMemo<GroupOption[]>(() => {
    const options = new Map<string, GroupOption>()
    for (const plan of plans) {
      const key = `${plan.group_name ?? '—'}::${plan.spec_code}`
      if (!options.has(key)) {
        options.set(key, {
          key,
          label: `Группа ${plan.group_name ?? '—'} — ${plan.spec_code} ${plan.spec_name}`,
          plan,
        })
      }
    }
    return [...options.values()].sort((a, b) => a.label.localeCompare(b.label, 'ru'))
  }, [plans])

  const selectedOption = groupOptions.find((option) => option.key === groupKey) ?? null
  const selectedPlan = selectedOption?.plan ?? null
  const disciplinesQuery = useAvailableDisciplinesQuery(selectedPlan?.id ?? '')
  const disciplines = disciplinesQuery.data ?? []

  const handleYearChange = (value: string): void => {
    setYear(value)
    setGroupKey('')
    setDisciplineId('')
  }

  const handleGroupChange = (value: string): void => {
    setGroupKey(value)
    setDisciplineId('')
  }

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault()
    if (!selectedPlan || !disciplineId) return
    try {
      const created = await createMutation.mutateAsync({
        plan_id: selectedPlan.id,
        discipline_id: disciplineId,
        group_name: selectedPlan.group_name ?? undefined,
      })
      toast.success('Черновик создан — заполните этапы')
      navigate(`/work-programs/${created.id}`)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать рабочую программу'))
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Новая рабочая программа</CardTitle>
        <CardDescription>
          Выберите год, учебный план и дисциплину. Уже созданные дисциплины в списке не
          отображаются.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          <div className="space-y-2">
            <Label htmlFor="create-year">Год начала</Label>
            <Select value={year || '__none__'} onValueChange={handleYearChange}>
              <SelectTrigger id="create-year" aria-label="Год начала обучения">
                <SelectValue placeholder="Выберите год" />
              </SelectTrigger>
              <SelectContent>
                {(yearsQuery.data ?? []).map((item) => (
                  <SelectItem key={item} value={String(item)}>
                    {item}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="create-group">Группа и учебный план</Label>
            <Select
              value={groupKey || '__none__'}
              onValueChange={handleGroupChange}
              disabled={!year}
            >
              <SelectTrigger id="create-group" aria-label="Группа и учебный план">
                <SelectValue placeholder={year ? 'Выберите группу' : 'Сначала выберите год'} />
              </SelectTrigger>
              <SelectContent>
                {groupOptions.map((option) => (
                  <SelectItem key={option.key} value={option.key}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {selectedPlan ? (
              <p className="text-sm text-muted-foreground">
                {programKindLabel(selectedPlan.program_kind)}: {selectedPlan.spec_code} —{' '}
                {selectedPlan.spec_name}
              </p>
            ) : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="create-discipline">Дисциплина</Label>
            <Select
              value={disciplineId || '__none__'}
              onValueChange={setDisciplineId}
              disabled={!selectedPlan || disciplinesQuery.isPending}
            >
              <SelectTrigger id="create-discipline" aria-label="Дисциплина">
                <SelectValue
                  placeholder={
                    !selectedPlan
                      ? 'Сначала выберите группу'
                      : disciplines.length === 0
                        ? 'Все дисциплины уже имеют программы'
                        : 'Выберите дисциплину'
                  }
                />
              </SelectTrigger>
              <SelectContent>
                {disciplines.map((discipline) => (
                  <SelectItem key={discipline.id} value={discipline.id}>
                    {discipline.index ? `${discipline.index} ` : ''}
                    {discipline.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {selectedPlan && disciplinesQuery.isPending ? (
              <Spinner label="Проверяем доступные дисциплины..." />
            ) : null}
            {selectedPlan && disciplinesQuery.data && disciplines.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                Для этого учебного плана все дисциплины уже используются.
              </p>
            ) : null}
          </div>

          <Button
            type="submit"
            disabled={!selectedPlan || !disciplineId || createMutation.isPending}
          >
            <Plus className="h-4 w-4" />
            {createMutation.isPending ? 'Создание...' : 'Создать и перейти к этапам'}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
