import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm } from 'react-hook-form'
import { cmkFormSchema, type CmkFormValues } from '@/entities/cmk/schema'
import type { UserShort } from '@/entities/user/types'
import { Button } from '@/shared/ui/button'
import { Combobox } from '@/shared/ui/combobox'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

interface CmkFormProps {
  defaultValues: CmkFormValues
  users: UserShort[]
  isSubmitting: boolean
  submitLabel: string
  onCancel: () => void
  onSubmit: (values: CmkFormValues) => Promise<void>
}

export function CmkForm({
  defaultValues,
  users,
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
            <Combobox
              id="cmk-chair"
              value={field.value || null}
              onChangeValue={(next) => field.onChange(next)}
              options={users.map((user) => ({
                value: user.id,
                label: user.short_name,
                hint: user.login,
              }))}
              noneLabel="Без председателя"
              placeholder="Без председателя"
            />
          )}
        />
        <FormError message={errors.chair_id?.message} />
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
