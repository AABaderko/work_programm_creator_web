import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm } from 'react-hook-form'
import type { ZodType } from 'zod'
import type { Role } from '@/entities/role/types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Switch } from '@/shared/ui/switch'

export interface UserFormValues {
  login: string
  email: string
  password: string
  role_id: string
  is_active: boolean
}

interface UserFormProps {
  schema: ZodType<UserFormValues>
  defaultValues: UserFormValues
  roles: Role[]
  isSubmitting: boolean
  submitLabel: string
  showPasswordHint?: boolean
  onCancel: () => void
  onSubmit: (values: UserFormValues) => Promise<void>
}

export function UserForm({
  schema,
  defaultValues,
  roles,
  isSubmitting,
  submitLabel,
  showPasswordHint = false,
  onCancel,
  onSubmit,
}: UserFormProps): JSX.Element {
  const form = useForm<UserFormValues>({
    resolver: zodResolver(schema),
    defaultValues,
  })
  const errors = form.formState.errors

  return (
    <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="user-login">Логин</Label>
          <Input id="user-login" placeholder="ivanov" {...form.register('login')} />
          <FormError message={errors.login?.message} />
        </div>

        <div className="space-y-2">
          <Label htmlFor="user-email">Email</Label>
          <Input
            id="user-email"
            type="email"
            placeholder="ivanov@example.com"
            {...form.register('email')}
          />
          <FormError message={errors.email?.message} />
        </div>
      </div>

      <div className="space-y-2">
        <Label htmlFor="user-password">Пароль</Label>
        <Input
          id="user-password"
          type="password"
          autoComplete="new-password"
          placeholder={showPasswordHint ? 'Оставьте пустым, чтобы не менять' : 'Минимум 8 символов'}
          {...form.register('password')}
        />
        <FormError message={errors.password?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="user-role">Роль</Label>
        <Controller
          control={form.control}
          name="role_id"
          render={({ field }) => (
            <Select value={field.value} onValueChange={field.onChange}>
              <SelectTrigger id="user-role">
                <SelectValue placeholder="Выберите роль" />
              </SelectTrigger>
              <SelectContent>
                {roles.map((role) => (
                  <SelectItem key={role.id} value={role.id}>
                    {role.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        />
        <FormError message={errors.role_id?.message} />
      </div>

      <Controller
        control={form.control}
        name="is_active"
        render={({ field }) => (
          <div className="flex items-center gap-3">
            <Switch id="user-active" checked={field.value} onCheckedChange={field.onChange} />
            <Label htmlFor="user-active">Учётная запись активна</Label>
          </div>
        )}
      />

      <div className="flex justify-end gap-2 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
          Отмена
        </Button>
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Сохранение...' : submitLabel}
        </Button>
      </div>
    </form>
  )
}
