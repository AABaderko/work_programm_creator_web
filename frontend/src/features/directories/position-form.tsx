import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { positionFormSchema, type PositionFormValues } from '@/entities/position/schema'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

interface PositionFormProps {
  defaultValues: PositionFormValues
  isSubmitting: boolean
  submitLabel: string
  onCancel: () => void
  onSubmit: (values: PositionFormValues) => Promise<void>
  codeReadOnly?: boolean
}

export function PositionForm({
  defaultValues,
  isSubmitting,
  submitLabel,
  onCancel,
  onSubmit,
  codeReadOnly = false,
}: PositionFormProps): JSX.Element {
  const form = useForm<PositionFormValues>({
    resolver: zodResolver(positionFormSchema),
    defaultValues,
  })
  const errors = form.formState.errors

  return (
    <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
      <div className="space-y-2">
        <Label htmlFor="position-code">Код</Label>
        <Input
          id="position-code"
          placeholder="teacher"
          disabled={codeReadOnly}
          {...form.register('code')}
        />
        {codeReadOnly ? (
          <p className="text-xs text-muted-foreground">Код системной должности нельзя изменить.</p>
        ) : null}
        <FormError message={errors.code?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="position-name">Наименование</Label>
        <Input id="position-name" placeholder="Преподаватель" {...form.register('name')} />
        <FormError message={errors.name?.message} />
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
