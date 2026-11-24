import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm } from 'react-hook-form'
import { cmkFormSchema, type CmkFormValues } from '@/entities/cmk/schema'
import type { Department } from '@/entities/department/types'
import type { UserShort } from '@/entities/user/types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'

/** Значение пункта «не назначен»: Radix Select не поддерживает пустую строку. */
const NONE_VALUE = '__none__'

interface CmkFormProps {
  defaultValues: CmkFormValues
  users: UserShort[]
  departments: Department[]
  isSubmitting: boolean
  submitLabel: string
  onCancel: () => void
  onSubmit: (values: CmkFormValues) => Promise<void>
}

export function CmkForm({
  defaultValues,
  users,
  departments,
  isSubmitting,
  submitLabel,
  onCancel,
  onSubmit,
}: CmkFormProps): JSX.Element {
  const form = useForm<CmkFormValues>({
    resolver: zodResolver(cmkFormSchema),
    defaultValues,
  })
  const errors = form.formState.errors

  return (
    <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
      <div className="space-y-2">
        <Label htmlFor="cmk-code">Код</Label>
        <Input id="cmk-code" placeholder="АИТ" {...form.register('code')} />
        <FormError message={errors.code?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="cmk-name">Наименование</Label>
        <Input
          id="cmk-name"
          placeholder="ЦМК информационных технологий"
          {...form.register('name')}
        />
        <FormError message={errors.name?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="cmk-chair">Председатель ЦМК</Label>
        <Controller
          control={form.control}
          name="chair_id"
          render={({ field }) => (
            <Select
              value={field.value || NONE_VALUE}
              onValueChange={(value) => field.onChange(value === NONE_VALUE ? '' : value)}
            >
              <SelectTrigger id="cmk-chair">
                <SelectValue placeholder="Без председателя" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={NONE_VALUE}>Без председателя</SelectItem>
                {users.map((user) => (
                  <SelectItem key={user.id} value={user.id}>
                    {user.full_name} ({user.login})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        />
        <FormError message={errors.chair_id?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="cmk-department">Отделение</Label>
        <Controller
          control={form.control}
          name="department_id"
          render={({ field }) => (
            <Select
              value={field.value || NONE_VALUE}
              onValueChange={(value) => field.onChange(value === NONE_VALUE ? '' : value)}
            >
              <SelectTrigger id="cmk-department">
                <SelectValue placeholder="Без отделения" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={NONE_VALUE}>Без отделения</SelectItem>
                {departments.map((department) => (
                  <SelectItem key={department.id} value={department.id}>
                    {department.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        />
        <FormError message={errors.department_id?.message} />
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
