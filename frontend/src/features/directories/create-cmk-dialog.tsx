import { useState } from 'react'
import { toast } from 'sonner'
import { Plus } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useCreateCmkMutation } from '@/entities/cmk/hooks'
import type { CmkFormValues } from '@/entities/cmk/schema'
import type { CreateCmkRequest } from '@/entities/cmk/types'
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

const EMPTY_VALUES: CmkFormValues = { code: '', name: '', chair_id: '' }

export function CreateCmkDialog({ users }: { users: UserShort[] }): JSX.Element {
  const [open, setOpen] = useState(false)
  const createMutation = useCreateCmkMutation()

  const handleSubmit = async (values: CmkFormValues): Promise<void> => {
    const payload: CreateCmkRequest = {
      code: values.code,
      name: values.name,
      chair_id: values.chair_id || null,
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
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Новая ЦМК</DialogTitle>
          <DialogDescription>Укажите наименование и председателя комиссии.</DialogDescription>
        </DialogHeader>
        <CmkForm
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
