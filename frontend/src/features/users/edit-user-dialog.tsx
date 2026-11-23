import { useState } from 'react'
import { toast } from 'sonner'
import { Pencil } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useRolesQuery } from '@/entities/role/hooks'
import { useUpdateUserMutation } from '@/entities/user/hooks'
import { updateUserSchema } from '@/entities/user/schema'
import type { UpdateUserRequest, User } from '@/entities/user/types'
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

export function EditUserDialog({ user }: { user: User }): JSX.Element {
  const [open, setOpen] = useState(false)
  const rolesQuery = useRolesQuery()
  const updateMutation = useUpdateUserMutation()

  const defaultValues: UserFormValues = {
    login: user.login,
    email: user.email,
    password: '',
    role_id: user.role.id,
    is_active: user.is_active,
  }

  const handleSubmit = async (values: UserFormValues): Promise<void> => {
    const payload: UpdateUserRequest = {
      login: values.login,
      email: values.email,
      role_id: values.role_id,
      is_active: values.is_active,
    }
    if (values.password) payload.password = values.password

    try {
      await updateMutation.mutateAsync({ id: user.id, payload })
      toast.success('Пользователь обновлён')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось обновить пользователя'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={`Редактировать ${user.login}`}>
          <Pencil className="h-4 w-4" />
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Редактирование пользователя</DialogTitle>
          <DialogDescription>Логин: {user.login}</DialogDescription>
        </DialogHeader>
        {rolesQuery.isPending ? (
          <Spinner label="Загружаем роли..." />
        ) : (
          <UserForm
            schema={updateUserSchema}
            defaultValues={defaultValues}
            roles={rolesQuery.data ?? []}
            isSubmitting={updateMutation.isPending}
            submitLabel="Сохранить"
            showPasswordHint
            onCancel={() => setOpen(false)}
            onSubmit={handleSubmit}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}
