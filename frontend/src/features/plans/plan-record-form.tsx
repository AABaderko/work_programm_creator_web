import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm, type Resolver } from 'react-hook-form'
import type { z } from 'zod'
import type { PlanFieldDescriptor, PlanFormValues } from '@/features/plans/resource-types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'

/** Radix Select не допускает пустую строку в качестве значения пункта. */
const NONE_VALUE = '__none__'

interface PlanRecordFormProps<TForm extends PlanFormValues> {
  fields: PlanFieldDescriptor[]
  schema: z.ZodType<TForm>
  defaultValues: TForm
  isSubmitting: boolean
  submitLabel: string
  onCancel: () => void
  onSubmit: (values: TForm) => Promise<void>
}

/** Универсальная RHF + Zod форма для записи любого справочника учебного плана. */
export function PlanRecordForm<TForm extends PlanFormValues>({
  fields,
  schema,
  defaultValues,
  isSubmitting,
  submitLabel,
  onCancel,
  onSubmit,
}: PlanRecordFormProps<TForm>): JSX.Element {
  const form = useForm<PlanFormValues>({
    resolver: zodResolver(schema) as unknown as Resolver<PlanFormValues>,
    defaultValues,
  })
  const errors = form.formState.errors

  return (
    <form
      className="space-y-4"
      onSubmit={form.handleSubmit((values) => void onSubmit(values as TForm))}
      noValidate
    >
      {fields.map((descriptor) => {
        const name = descriptor.name
        const fieldId = `plan-field-${descriptor.name}`
        const error = errors[name]
        const message =
          error && 'message' in error && typeof error.message === 'string'
            ? error.message
            : undefined

        return (
          <div className="space-y-2" key={descriptor.name}>
            <Label htmlFor={fieldId}>{descriptor.label}</Label>
            {descriptor.kind === 'select' ? (
              <Controller
                control={form.control}
                name={name}
                render={({ field }) => (
                  <Select
                    value={String(field.value ?? '') || NONE_VALUE}
                    onValueChange={(value) => field.onChange(value === NONE_VALUE ? '' : value)}
                  >
                    <SelectTrigger id={fieldId} aria-invalid={Boolean(message)}>
                      <SelectValue placeholder={`Выберите: ${descriptor.label}`} />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value={NONE_VALUE}>Не выбрано</SelectItem>
                      {descriptor.options?.map((option) => (
                        <SelectItem key={option.value} value={option.value}>
                          {option.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
            ) : (
              <Input
                id={fieldId}
                type={descriptor.kind}
                placeholder={descriptor.placeholder}
                aria-invalid={Boolean(message)}
                className={message ? 'border-destructive' : undefined}
                {...form.register(name)}
              />
            )}
            <FormError message={message} />
          </div>
        )
      })}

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
