import { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2 } from 'lucide-react'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Switch } from '@/shared/ui/switch'
import type { WorkProgramStepProps } from './types'

/** Этап 1: сверка дисциплины, специальности и ответственных лиц. */
export function StepVerification({
  detail,
  save,
  reportErrors,
}: WorkProgramStepProps): JSX.Element {
  const [groupName, setGroupName] = useState(detail.group_name ?? '')

  useEffect(() => {
    const errors: string[] = []
    if (!groupName.trim()) errors.push('Укажите группу')
    if (!detail.verified) errors.push('Подтвердите проверку данных')
    reportErrors(errors)
  }, [groupName, detail.verified, reportErrors])

  const handleGroupChange = (value: string): void => {
    setGroupName(value)
    save({ group_name: value })
  }

  const handleVerifiedChange = (checked: boolean): void => {
    save({ verified: checked })
  }

  // После прохождения этапа подтверждение нельзя снять: переключатель больше
  // не отображается, остаётся только подпись.
  const isVerificationLocked = detail.verified && detail.current_step > 1

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Дисциплина</p>
          <p className="mt-1 font-medium">
            {detail.discipline_index ? `${detail.discipline_index} ` : ''}
            {detail.discipline_name}
          </p>
        </div>
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">
            Специальность / профессия
          </p>
          <p className="mt-1 font-medium">
            {detail.spec_code} — {detail.spec_name}
          </p>
        </div>
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Год начала</p>
          <p className="mt-1 font-medium">{detail.year_begin}</p>
        </div>
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Автор</p>
          <p className="mt-1 font-medium">{detail.created_by_name ?? '—'}</p>
        </div>
      </div>

      <div className="space-y-2">
        <Label htmlFor="step-group">Группа</Label>
        <Input
          id="step-group"
          value={groupName}
          onChange={(event) => handleGroupChange(event.target.value)}
          placeholder="Например, 956"
        />
      </div>

      {(() => {
        const isDoc = (label: string) => label.startsWith('Протокол') || label.startsWith('Приказ')
        const people = detail.responsible.filter((p) => !isDoc(p.label))
        const docs = detail.responsible.filter((p) => isDoc(p.label))
        const renderRow = (person: (typeof detail.responsible)[number]) => (
          <div
            key={person.label}
            className="flex items-center justify-between gap-4 px-4 py-2 text-sm"
          >
            <span className="text-muted-foreground">{person.label}</span>
            {person.full_name ? (
              <span className="font-medium">{person.full_name}</span>
            ) : isDoc(person.label) ? (
              <span className="text-muted-foreground">не указан</span>
            ) : (
              <span className="flex items-center gap-1 text-destructive">
                <AlertTriangle className="h-3.5 w-3.5" />
                не назначен
              </span>
            )}
          </div>
        )
        return (
          <>
            <div className="space-y-2">
              <h3 className="text-sm font-semibold">Ответственные лица</h3>
              <div className="divide-y rounded-md border">{people.map(renderRow)}</div>
            </div>
            {docs.length > 0 ? (
              <div className="space-y-2">
                <h3 className="text-sm font-semibold">Документы</h3>
                <div className="divide-y rounded-md border">{docs.map(renderRow)}</div>
              </div>
            ) : null}
          </>
        )
      })()}

      <div className="flex items-center gap-3 rounded-md border bg-muted/30 p-4">
        {isVerificationLocked ? null : (
          <Switch
            id="step-verified"
            checked={detail.verified}
            onCheckedChange={handleVerifiedChange}
          />
        )}
        <Label
          htmlFor={isVerificationLocked ? undefined : 'step-verified'}
          className="flex items-center gap-2"
        >
          <CheckCircle2 className="h-4 w-4 text-green-600" />
          Данные проверены — можно переходить к следующему этапу
        </Label>
      </div>
    </div>
  )
}
