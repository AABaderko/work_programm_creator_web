import { useState } from 'react'
import { Plus } from 'lucide-react'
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

interface PlanCreateDialogProps<TRow, TForm extends PlanFormValues> {
  config: PlanResourceConfig<TRow, TForm>
  isPending: boolean
  onSubmit: (values: TForm) => Promise<void>
}

export function PlanCreateDialog<TRow, TForm extends PlanFormValues>({
  config,
  isPending,
  onSubmit,
}: PlanCreateDialogProps<TRow, TForm>): JSX.Element {
  const [open, setOpen] = useState(false)

  const handleSubmit = async (values: TForm): Promise<void> => {
    try {
      await onSubmit(values)
      toast.success('Запись создана')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать запись'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          Добавить
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Новая запись: {config.entityLabel}</DialogTitle>
          <DialogDescription>Заполните поля и сохраните запись.</DialogDescription>
        </DialogHeader>
        <PlanRecordForm
          fields={config.fields}
          schema={config.schema}
          defaultValues={config.emptyValues}
          isSubmitting={isPending}
          submitLabel="Создать"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
