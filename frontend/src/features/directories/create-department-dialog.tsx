import { useState } from 'react'
import { toast } from 'sonner'
import { Plus } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useCreateDepartmentMutation } from '@/entities/department/hooks'
import type { DepartmentFormValues } from '@/entities/department/schema'
import type { CreateDepartmentRequest } from '@/entities/department/types'
import type { UserShort } from '@/entities/user/types'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/ui/dialog'
import { DepartmentForm } from '@/features/directories/department-form'

const EMPTY_VALUES: DepartmentFormValues = { code: '', name: '', head_id: '' }

export function CreateDepartmentDialog({ users }: { users: UserShort[] }): JSX.Element {
  const [open, setOpen] = useState(false)
  const createMutation = useCreateDepartmentMutation()

  const handleSubmit = async (values: DepartmentFormValues): Promise<void> => {
    const payload: CreateDepartmentRequest = {
      code: values.code,
      name: values.name,
      head_id: values.head_id || null,
    }
    try {
      await createMutation.mutateAsync(payload)
      toast.success('Отделение создано')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать отделение'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          Создать отделение
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Новое отделение</DialogTitle>
          <DialogDescription>Добавьте отделение и назначьте заведующего.</DialogDescription>
        </DialogHeader>
        <DepartmentForm
          defaultValues={EMPTY_VALUES}
          users={users}
          isSubmitting={createMutation.isPending}
          submitLabel="Создать"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
