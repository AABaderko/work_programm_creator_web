import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm } from 'react-hook-form'
import type { ZodType } from 'zod'
import type { Cmk } from '@/entities/cmk/types'
import type { Position } from '@/entities/position/types'
import type { Role } from '@/entities/role/types'
import { Button } from '@/shared/ui/button'
import { Combobox } from '@/shared/ui/combobox'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Switch } from '@/shared/ui/switch'

export interface UserFormValues {
  login: string
  last_name: string
  first_name: string
  patronymic: string
  email: string
  password: string
  role_id: string
  position_id: string
  cmk_id: string
  is_active: boolean
}

interface UserFormProps {
  schema: ZodType<UserFormValues>
  defaultValues: UserFormValues
  roles: Role[]
  positions: Position[]
  cmks: Cmk[]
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
  positions,
  cmks,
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
          <Label htmlFor="user-last-name">Фамилия</Label>
          <Input id="user-last-name" placeholder="Иванов" {...form.register('last_name')} />
          <FormError message={errors.last_name?.message} />
        </div>

        <div className="space-y-2">
          <Label htmlFor="user-first-name">Имя</Label>
          <Input id="user-first-name" placeholder="Иван" {...form.register('first_name')} />
          <FormError message={errors.first_name?.message} />
        </div>

        <div className="space-y-2">
          <Label htmlFor="user-patronymic">Отчество</Label>
          <Input id="user-patronymic" placeholder="Иванович" {...form.register('patronymic')} />
          <FormError message={errors.patronymic?.message} />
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

        <div className="space-y-2">
          <Label htmlFor="user-password">Пароль</Label>
          <Input
            id="user-password"
            type="password"
            autoComplete="new-password"
            placeholder={
              showPasswordHint ? 'Оставьте пустым, чтобы не менять' : 'Минимум 8 символов'
            }
            {...form.register('password')}
          />
          <FormError message={errors.password?.message} />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="user-role">Роль</Label>
          <Controller
            control={form.control}
            name="role_id"
            render={({ field }) => (
              <Combobox
                id="user-role"
                value={field.value || null}
                onChangeValue={(next) => field.onChange(next)}
                options={roles.map((role) => ({
                  value: role.id,
                  label: role.name,
                  hint: role.code,
                }))}
                placeholder="Выберите роль"
              />
            )}
          />
          <FormError message={errors.role_id?.message} />
        </div>

        <div className="space-y-2">
          <Label htmlFor="user-position">Должность</Label>
          <Controller
            control={form.control}
            name="position_id"
            render={({ field }) => (
              <Combobox
                id="user-position"
                value={field.value || null}
                onChangeValue={(next) => field.onChange(next)}
                options={positions.map((position) => ({
                  value: position.id,
                  label: position.name,
                  hint: position.code,
                }))}
                noneLabel="Без должности"
                placeholder="Без должности"
              />
            )}
          />
          <FormError message={errors.position_id?.message} />
        </div>

        <div className="space-y-2">
          <Label htmlFor="user-cmk">ЦМК</Label>
          <Controller
            control={form.control}
            name="cmk_id"
            render={({ field }) => (
              <Combobox
                id="user-cmk"
                value={field.value || null}
                onChangeValue={(next) => field.onChange(next)}
                options={cmks.map((cmk) => ({
                  value: cmk.id,
                  label: cmk.code,
                  hint: cmk.name,
                }))}
                noneLabel="Без ЦМК"
                placeholder="Без ЦМК"
              />
            )}
          />
          <FormError message={errors.cmk_id?.message} />
        </div>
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
