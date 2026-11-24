import { useState } from 'react'
import { toast } from 'sonner'
import { Pencil } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useUpdateDepartmentMutation } from '@/entities/department/hooks'
import type { DepartmentFormValues } from '@/entities/department/schema'
import type { Department, UpdateDepartmentRequest } from '@/entities/department/types'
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

interface EditDepartmentDialogProps {
  department: Department
  users: UserShort[]
}

export function EditDepartmentDialog({
  department,
  users,
}: EditDepartmentDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const updateMutation = useUpdateDepartmentMutation()

  const defaultValues: DepartmentFormValues = {
    code: department.code,
    name: department.name,
    head_id: department.head?.id ?? '',
  }

  const handleSubmit = async (values: DepartmentFormValues): Promise<void> => {
    const payload: UpdateDepartmentRequest = {
      code: values.code,
      name: values.name,
      head_id: values.head_id || null,
    }
    try {
      await updateMutation.mutateAsync({ id: department.id, payload })
      toast.success('Отделение обновлено')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось обновить отделение'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Редактировать ${department.code}`}
          title={`Редактировать ${department.name}`}
        >
          <Pencil className="h-4 w-4" />
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Редактирование отделения</DialogTitle>
          <DialogDescription>Код: {department.code}</DialogDescription>
        </DialogHeader>
        <DepartmentForm
          defaultValues={defaultValues}
          users={users}
          isSubmitting={updateMutation.isPending}
          submitLabel="Сохранить"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
