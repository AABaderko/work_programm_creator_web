import { useState } from 'react'
import { toast } from 'sonner'
import { Pencil } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useUpdateCmkMutation } from '@/entities/cmk/hooks'
import type { CmkFormValues } from '@/entities/cmk/schema'
import type { Cmk, UpdateCmkRequest } from '@/entities/cmk/types'
import type { Department } from '@/entities/department/types'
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
import { CmkForm } from '@/features/directories/cmk-form'

interface EditCmkDialogProps {
  cmk: Cmk
  users: UserShort[]
  departments: Department[]
}

export function EditCmkDialog({ cmk, users, departments }: EditCmkDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const updateMutation = useUpdateCmkMutation()

  const defaultValues: CmkFormValues = {
    code: cmk.code,
    name: cmk.name,
    chair_id: cmk.chair?.id ?? '',
    department_id: cmk.department?.id ?? '',
  }

  const handleSubmit = async (values: CmkFormValues): Promise<void> => {
    const payload: UpdateCmkRequest = {
      code: values.code,
      name: values.name,
      chair_id: values.chair_id || null,
      department_id: values.department_id || null,
    }
    try {
      await updateMutation.mutateAsync({ id: cmk.id, payload })
      toast.success('ЦМК обновлена')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось обновить ЦМК'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Редактировать ${cmk.code}`}
          title={`Редактировать ${cmk.name}`}
        >
          <Pencil className="h-4 w-4" />
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Редактирование ЦМК</DialogTitle>
          <DialogDescription>Код: {cmk.code}</DialogDescription>
        </DialogHeader>
        <CmkForm
          defaultValues={defaultValues}
          users={users}
          departments={departments}
          isSubmitting={updateMutation.isPending}
          submitLabel="Сохранить"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
