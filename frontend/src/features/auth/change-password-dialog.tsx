import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { changePasswordSchema, type ChangePasswordFormValues } from '@/entities/user/schema'
import { useChangePasswordMutation } from '@/entities/user/hooks'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/shared/ui/dialog'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

const EMPTY_VALUES: ChangePasswordFormValues = {
  current_password: '',
  new_password: '',
  confirm_password: '',
}

interface ChangePasswordDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

/** Диалог смены собственного пароля: текущий, новый и его подтверждение. */
export function ChangePasswordDialog({
  open,
  onOpenChange,
}: ChangePasswordDialogProps): JSX.Element {
  const changeMutation = useChangePasswordMutation()
  const form = useForm<ChangePasswordFormValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: EMPTY_VALUES,
  })

  const handleSubmit = form.handleSubmit(async (values) => {
    try {
      await changeMutation.mutateAsync({
        current_password: values.current_password,
        new_password: values.new_password,
      })
      toast.success('Пароль изменён')
      onOpenChange(false)
      form.reset(EMPTY_VALUES)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сменить пароль'))
    }
  })

  const closeDialog = (): void => {
    onOpenChange(false)
    form.reset(EMPTY_VALUES)
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) closeDialog()
      }}
    >
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Сменить пароль</DialogTitle>
          <DialogDescription>
            Введите текущий пароль и новый пароль (минимум 8 символов).
          </DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          <div className="space-y-2">
            <Label htmlFor="current_password">Текущий пароль</Label>
            <Input
              id="current_password"
              type="password"
              autoComplete="current-password"
              aria-invalid={Boolean(form.formState.errors.current_password)}
              {...form.register('current_password')}
            />
            <FormError message={form.formState.errors.current_password?.message} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="new_password">Новый пароль</Label>
            <Input
              id="new_password"
              type="password"
              autoComplete="new-password"
              aria-invalid={Boolean(form.formState.errors.new_password)}
              {...form.register('new_password')}
            />
            <FormError message={form.formState.errors.new_password?.message} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="confirm_password">Повторите новый пароль</Label>
            <Input
              id="confirm_password"
              type="password"
              autoComplete="new-password"
              aria-invalid={Boolean(form.formState.errors.confirm_password)}
              {...form.register('confirm_password')}
            />
            <FormError message={form.formState.errors.confirm_password?.message} />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={closeDialog}>
              Отмена
            </Button>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? 'Сохранение...' : 'Сменить пароль'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
