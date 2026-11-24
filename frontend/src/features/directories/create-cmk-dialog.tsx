import { useState } from 'react'
import { toast } from 'sonner'
import { Plus } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useCreateCmkMutation } from '@/entities/cmk/hooks'
import type { CmkFormValues } from '@/entities/cmk/schema'
import type { CreateCmkRequest } from '@/entities/cmk/types'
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

const EMPTY_VALUES: CmkFormValues = { code: '', name: '', chair_id: '', department_id: '' }

interface CreateCmkDialogProps {
  users: UserShort[]
  departments: Department[]
}

export function CreateCmkDialog({ users, departments }: CreateCmkDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const createMutation = useCreateCmkMutation()

  const handleSubmit = async (values: CmkFormValues): Promise<void> => {
    const payload: CreateCmkRequest = {
      code: values.code,
      name: values.name,
      chair_id: values.chair_id || null,
      department_id: values.department_id || null,
    }
    try {
      await createMutation.mutateAsync(payload)
      toast.success('ЦМК создана')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать ЦМК'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          Создать ЦМК
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Новая ЦМК</DialogTitle>
          <DialogDescription>
            Укажите наименование, председателя и отделение комиссии.
          </DialogDescription>
        </DialogHeader>
        <CmkForm
          defaultValues={EMPTY_VALUES}
          users={users}
          departments={departments}
          isSubmitting={createMutation.isPending}
          submitLabel="Создать"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
