import { Search } from 'lucide-react'
import { Combobox } from '@/shared/ui/combobox'
import { Input } from '@/shared/ui/input'
interface PlanListFiltersProps {
  search: string
  year: string
  years: number[]
  onSearchChange: (value: string) => void
  onYearChange: (value: string) => void
}
/** Поиск и фильтр по году начала: значения года приходят из списка учебных планов в БД. */
export function PlanListFilters({
  search,
  year,
  years,
  onSearchChange,
  onYearChange,
}: PlanListFiltersProps): JSX.Element {
  return (
    <div className="flex flex-col gap-3 sm:flex-row">
      <div className="relative flex-1">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          aria-label="Поиск учебных планов"
          className="pl-9"
          placeholder="Поиск по шифру или названию"
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
        />
      </div>
      <div className="sm:w-56">
        <Combobox
          ariaLabel="Фильтр по году начала"
          value={year || null}
          onChangeValue={(value) => onYearChange(value)}
          options={years.map((item) => ({ value: String(item), label: String(item) }))}
          noneLabel="Все"
          placeholder="Все"
        />
      </div>
    </div>
  )
}
