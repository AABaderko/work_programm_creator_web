import type { PlanFieldOption } from '@/features/plans/resource-types'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'

const NONE_VALUE = '__none__'

interface PlanParentSelectProps {
  label: string
  options: PlanFieldOption[]
  value: string
  onChange: (value: string) => void
}

/** Выбор родительской записи для вложенных таблиц (семестры, аттестации, связи). */
export function PlanParentSelect({
  label,
  options,
  value,
  onChange,
}: PlanParentSelectProps): JSX.Element {
  return (
    <div className="w-full space-y-2 sm:w-72">
      <Label htmlFor={`parent-select-${label}`}>{label}</Label>
      <Select
        value={value || NONE_VALUE}
        onValueChange={(next) => onChange(next === NONE_VALUE ? '' : next)}
      >
        <SelectTrigger id={`parent-select-${label}`} aria-label={label}>
          <SelectValue placeholder={`Выберите: ${label}`} />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={NONE_VALUE}>Не выбрано</SelectItem>
          {options.map((option) => (
            <SelectItem key={option.value} value={option.value}>
              {option.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}
