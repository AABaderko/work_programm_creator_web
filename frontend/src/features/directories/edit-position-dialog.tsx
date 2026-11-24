import { useState } from 'react'
import { toast } from 'sonner'
import { Pencil } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useUpdatePositionMutation } from '@/entities/position/hooks'
import type { PositionFormValues } from '@/entities/position/schema'
import type { Position } from '@/entities/position/types'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/ui/dialog'
import { PositionForm } from '@/features/directories/position-form'

export function EditPositionDialog({ position }: { position: Position }): JSX.Element {
  const [open, setOpen] = useState(false)
  const updateMutation = useUpdatePositionMutation()

  const defaultValues: PositionFormValues = {
    code: position.code,
    name: position.name,
  }

  const handleSubmit = async (values: PositionFormValues): Promise<void> => {
    try {
      await updateMutation.mutateAsync({ id: position.id, payload: values })
      toast.success('Должность обновлена')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось обновить должность'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={`Редактировать ${position.code}`}>
          <Pencil className="h-4 w-4" />
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Редактирование должности</DialogTitle>
          <DialogDescription>Код: {position.code}</DialogDescription>
        </DialogHeader>
        <PositionForm
          defaultValues={defaultValues}
          isSubmitting={updateMutation.isPending}
          submitLabel="Сохранить"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
          codeReadOnly={position.is_system}
        />
      </DialogContent>
    </Dialog>
  )
}
