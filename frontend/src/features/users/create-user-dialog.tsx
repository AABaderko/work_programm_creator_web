import { useState } from 'react'
import { toast } from 'sonner'
import { Plus } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useRolesQuery } from '@/entities/role/hooks'
import { createUserSchema } from '@/entities/user/schema'
import { useCreateUserMutation } from '@/entities/user/hooks'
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
  email: '',
  password: '',
  role_id: '',
  is_active: true,
}

export function CreateUserDialog(): JSX.Element {
  const [open, setOpen] = useState(false)
  const rolesQuery = useRolesQuery()
  const createMutation = useCreateUserMutation()

  const handleSubmit = async (values: UserFormValues): Promise<void> => {
    try {
      await createMutation.mutateAsync({
        login: values.login,
        email: values.email,
        password: values.password,
        role_id: values.role_id,
        is_active: values.is_active,
      })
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
        {rolesQuery.isPending ? (
          <Spinner label="Загружаем роли..." />
        ) : (
          <UserForm
            schema={createUserSchema}
            defaultValues={EMPTY_VALUES}
            roles={rolesQuery.data ?? []}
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
