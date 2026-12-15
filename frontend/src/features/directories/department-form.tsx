import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm } from 'react-hook-form'
import { departmentFormSchema, type DepartmentFormValues } from '@/entities/department/schema'
import type { UserShort } from '@/entities/user/types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'

/** Значение пункта «не назначен»: Radix Select не поддерживает пустую строку. */
const NONE_VALUE = '__none__'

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
            <Select
              value={field.value || NONE_VALUE}
              onValueChange={(value) => field.onChange(value === NONE_VALUE ? '' : value)}
            >
              <SelectTrigger id="department-head">
                <SelectValue placeholder="Без заведующего" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={NONE_VALUE}>Без заведующего</SelectItem>
                {users.map((user) => (
                  <SelectItem key={user.id} value={user.id}>
                    {user.short_name} ({user.login})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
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
