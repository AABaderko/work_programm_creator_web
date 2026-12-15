import { useState } from 'react'
import { toast } from 'sonner'
import { Plus } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useCmksQuery } from '@/entities/cmk/hooks'
import { usePositionsQuery } from '@/entities/position/hooks'
import { useRolesQuery } from '@/entities/role/hooks'
import { createUserSchema } from '@/entities/user/schema'
import { useCreateUserMutation } from '@/entities/user/hooks'
import type { CreateUserRequest } from '@/entities/user/types'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/ui/dialog'
import { Spinner } from '@/shared/ui/spinner'
import { UserForm, type UserFormValues } from '@/features/users/user-form'

const EMPTY_VALUES: UserFormValues = {
  login: '',
  last_name: '',
  first_name: '',
  patronymic: '',
  email: '',
  password: '',
  role_id: '',
  position_id: '',
  cmk_id: '',
  is_active: true,
}

export function CreateUserDialog(): JSX.Element {
  const [open, setOpen] = useState(false)
  const rolesQuery = useRolesQuery()
  const positionsQuery = usePositionsQuery()
  const cmksQuery = useCmksQuery()
  const createMutation = useCreateUserMutation()

  const handleSubmit = async (values: UserFormValues): Promise<void> => {
    const payload: CreateUserRequest = {
      login: values.login,
      last_name: values.last_name,
      first_name: values.first_name,
      patronymic: values.patronymic || null,
      email: values.email,
      password: values.password,
      role_id: values.role_id,
      position_id: values.position_id || null,
      cmk_id: values.cmk_id || null,
      is_active: values.is_active,
    }
    try {
      await createMutation.mutateAsync(payload)
      toast.success('Пользователь создан')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать пользователя'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          Создать пользователя
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Новый пользователь</DialogTitle>
          <DialogDescription>Укажите данные и роль пользователя.</DialogDescription>
        </DialogHeader>
        {rolesQuery.isPending || positionsQuery.isPending || cmksQuery.isPending ? (
          <Spinner label="Загружаем справочники..." />
        ) : (
          <UserForm
            schema={createUserSchema}
            defaultValues={EMPTY_VALUES}
            roles={rolesQuery.data ?? []}
            positions={positionsQuery.data ?? []}
            cmks={cmksQuery.data ?? []}
            isSubmitting={createMutation.isPending}
            submitLabel="Создать"
            onCancel={() => setOpen(false)}
            onSubmit={handleSubmit}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}
