import { useState } from 'react'
import { toast } from 'sonner'
import { Plus } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useCreatePositionMutation } from '@/entities/position/hooks'
import type { PositionFormValues } from '@/entities/position/schema'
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

const EMPTY_VALUES: PositionFormValues = { code: '', name: '' }

export function CreatePositionDialog(): JSX.Element {
  const [open, setOpen] = useState(false)
  const createMutation = useCreatePositionMutation()

  const handleSubmit = async (values: PositionFormValues): Promise<void> => {
    try {
      await createMutation.mutateAsync(values)
      toast.success('Должность создана')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать должность'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          Создать должность
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Новая должность</DialogTitle>
          <DialogDescription>Добавьте должность в справочник.</DialogDescription>
        </DialogHeader>
        <PositionForm
          defaultValues={EMPTY_VALUES}
          isSubmitting={createMutation.isPending}
          submitLabel="Создать"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
