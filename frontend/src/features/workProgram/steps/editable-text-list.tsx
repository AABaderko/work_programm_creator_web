import { useEffect, useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'

interface EditableTextListProps {
  items: string[]
  placeholder: string
  addLabel: string
  errorMessage: string
  onChange: (items: string[]) => void
  reportErrors: (errors: string[]) => void
}

/** Простой редактируемый список строк: материалы, издания и т.п. */
export function EditableTextList({
  items,
  placeholder,
  addLabel,
  errorMessage,
  onChange,
  reportErrors,
}: EditableTextListProps): JSX.Element {
  const [rows, setRows] = useState<string[]>(items)

  useEffect(() => {
    reportErrors(rows.some((row) => row.trim()) ? [] : [errorMessage])
  }, [rows, errorMessage, reportErrors])

  const persist = (next: string[]): void => {
    setRows(next)
    onChange(next.map((row) => row.trim()).filter(Boolean))
  }

  return (
    <div className="space-y-3">
      {rows.length === 0 ? (
        <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
          Список пуст. Нажмите «{addLabel}».
        </div>
      ) : null}
      {rows.map((row, index) => (
        <div key={index} className="flex items-center gap-2">
          <Input
            value={row}
            placeholder={placeholder}
            aria-label={`${placeholder}: строка ${index + 1}`}
            onChange={(event) =>
              persist(
                rows.map((item, rowIndex) => (rowIndex === index ? event.target.value : item)),
              )
            }
          />
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label="Удалить строку"
            onClick={() => persist(rows.filter((_, rowIndex) => rowIndex !== index))}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      ))}
      <Button type="button" variant="outline" size="sm" onClick={() => persist([...rows, ''])}>
        <Plus className="h-4 w-4" />
        {addLabel}
      </Button>
    </div>
  )
}
