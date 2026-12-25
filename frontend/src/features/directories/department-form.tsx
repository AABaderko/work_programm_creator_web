import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm } from 'react-hook-form'
import { departmentFormSchema, type DepartmentFormValues } from '@/entities/department/schema'
import type { UserShort } from '@/entities/user/types'
import { Button } from '@/shared/ui/button'
import { Combobox } from '@/shared/ui/combobox'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

interface DepartmentFormProps {
  defaultValues: DepartmentFormValues
  users: UserShort[]
  isSubmitting: boolean
  submitLabel: string
  onCancel: () => void
  onSubmit: (values: DepartmentFormValues) => Promise<void>
}

export function DepartmentForm({
  defaultValues,
  users,
  isSubmitting,
  submitLabel,
  onCancel,
  onSubmit,
}: DepartmentFormProps): JSX.Element {
  const form = useForm<DepartmentFormValues>({
    resolver: zodResolver(departmentFormSchema),
    defaultValues,
  })
  const errors = form.formState.errors

  return (
    <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
      <div className="space-y-2">
        <Label htmlFor="department-code">Код</Label>
        <Input id="department-code" placeholder="АИТ" {...form.register('code')} />
        <FormError message={errors.code?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="department-name">Наименование</Label>
        <Input
          id="department-name"
          placeholder="Отделение информационных технологий"
          {...form.register('name')}
        />
        <FormError message={errors.name?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="department-head">Заведующий отделением</Label>
        <Controller
          control={form.control}
          name="head_id"
          render={({ field }) => (
            <Combobox
              id="department-head"
              value={field.value || null}
              onChangeValue={(next) => field.onChange(next)}
              options={users.map((user) => ({
                value: user.id,
                label: user.short_name,
                hint: user.login,
              }))}
              noneLabel="Без заведующего"
              placeholder="Без заведующего"
            />
          )}
        />
        <FormError message={errors.head_id?.message} />
      </div>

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
