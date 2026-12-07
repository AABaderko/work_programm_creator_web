import { useEffect, useState } from 'react'
import { Save } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  usePracticalSettingsQuery,
  useUpdatePracticalSettingsMutation,
} from '@/entities/workProgram/hooks'
import { PRACTICAL_COMPONENTS } from '@/entities/workProgram/lib/practical-components'
import type { PracticalComponent } from '@/entities/workProgram/types'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

/** Отдельное меню: какие виды работы входят в практическую подготовку. */
export function PracticalSettingsForm(): JSX.Element {
  const query = usePracticalSettingsQuery()
  const mutation = useUpdatePracticalSettingsMutation()
  const [selected, setSelected] = useState<PracticalComponent[]>([])

  useEffect(() => {
    if (query.data) setSelected(query.data.practical_components)
  }, [query.data])

  const toggle = (code: PracticalComponent, checked: boolean): void => {
    setSelected((current) =>
      checked
        ? [...current.filter((item) => item !== code), code]
        : current.filter((item) => item !== code),
    )
  }

  const handleSave = async (): Promise<void> => {
    if (selected.length === 0) {
      toast.error('Выберите хотя бы один вид работы')
      return
    }
    try {
      await mutation.mutateAsync(selected)
      toast.success('Настройки практической подготовки сохранены')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить настройки'))
    }
  }

  if (query.isPending) return <Spinner label="Загружаем настройки..." />

  return (
    <Card>
      <CardHeader>
        <CardTitle>Виды и подсчет часов</CardTitle>
        <CardDescription>
          Отметьте виды учебной работы, которые включаются в объём практической подготовки.
          Настройка применяется к новым рабочим программам.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          {PRACTICAL_COMPONENTS.map((component) => (
            <label
              key={component.code}
              className="flex cursor-pointer items-center gap-3 rounded-md border px-4 py-3 text-sm"
            >
              <input
                type="checkbox"
                checked={selected.includes(component.code)}
                onChange={(event) => toggle(component.code, event.target.checked)}
              />
              {component.label}
            </label>
          ))}
        </div>
        <Button
          type="button"
          onClick={() => void handleSave()}
          disabled={mutation.isPending || selected.length === 0}
        >
          <Save className="h-4 w-4" />
          {mutation.isPending ? 'Сохранение...' : 'Сохранить настройки'}
        </Button>
      </CardContent>
    </Card>
  )
}
