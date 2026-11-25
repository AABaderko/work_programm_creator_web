import { useState } from 'react'
import { Pencil } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { PlanRecordForm } from '@/features/plans/plan-record-form'
import type { PlanFormValues, PlanResourceConfig } from '@/features/plans/resource-types'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/ui/dialog'

interface PlanEditDialogProps<TRow, TForm extends PlanFormValues> {
  config: PlanResourceConfig<TRow, TForm>
  row: TRow
  isPending: boolean
  onSubmit: (id: string, values: TForm) => Promise<void>
}

export function PlanEditDialog<TRow, TForm extends PlanFormValues>({
  config,
  row,
  isPending,
  onSubmit,
}: PlanEditDialogProps<TRow, TForm>): JSX.Element {
  const [open, setOpen] = useState(false)
  const rowId = config.getRowId(row)

  const handleSubmit = async (values: TForm): Promise<void> => {
    try {
      await onSubmit(rowId, values)
      toast.success('Запись обновлена')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось обновить запись'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Редактировать ${config.getRowLabel(row)}`}
          title={`Редактировать ${config.getRowLabel(row)}`}
        >
          <Pencil className="h-4 w-4" />
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Редактирование: {config.entityLabel}</DialogTitle>
          <DialogDescription>{config.getRowLabel(row)}</DialogDescription>
        </DialogHeader>
        <PlanRecordForm
          fields={config.editFields ?? config.fields}
          schema={config.schema}
          defaultValues={config.toFormValues(row)}
          isSubmitting={isPending}
          submitLabel="Сохранить"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
