import { useState } from 'react'
import { zodResolver } from '@hookform/resolvers/zod'
import { Upload } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { useImportEducationalPlanMutation } from '@/entities/educationalPlan/hooks'
import {
  planUploadSchema,
  requiredGroupSchema,
  type PlanUploadFormValues,
} from '@/entities/educationalPlan/schema'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

interface PlanUploadFormProps {
  onUploaded?: (plan: EducationalPlan) => void
}

/** Загрузка .osf/.onf; при ошибке «не указана группа» поле группы выделяется для повтора. */
export function PlanUploadForm({ onUploaded }: PlanUploadFormProps): JSX.Element {
  const [groupRequired, setGroupRequired] = useState(false)
  const [fileInputKey, setFileInputKey] = useState(0)
  const uploadMutation = useImportEducationalPlanMutation()
  const schema = groupRequired ? requiredGroupSchema : planUploadSchema

  const form = useForm<PlanUploadFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { file: null, group: '' },
  })
  const errors = form.formState.errors

  const handleSubmit = async (values: PlanUploadFormValues): Promise<void> => {
    const file = values.file
    if (!(file instanceof File)) {
      form.setError('file', { type: 'manual', message: 'Выберите файл .osf или .onf' })
      return
    }

    try {
      const plan = await uploadMutation.mutateAsync({
        file,
        group: values.group.trim() || undefined,
        file_changed_at: new Date(file.lastModified).toISOString(),
      })
      toast.success('Учебный план загружен')
      setGroupRequired(false)
      form.reset({ file: null, group: '' })
      form.clearErrors()
      setFileInputKey((key) => key + 1)
      onUploaded?.(plan)
    } catch (error) {
      const message = getErrorMessage(error, 'Не удалось загрузить учебный план')
      toast.error(message)
      if (message.toLowerCase().includes('группа')) {
        setGroupRequired(true)
        form.setError('group', {
          type: 'server',
          message: 'Укажите группу и повторите загрузку файла',
        })
        form.setFocus('group')
      } else {
        form.setError('file', { type: 'server', message })
      }
    }
  }

  return (
    <form className="space-y-4" onSubmit={form.handleSubmit(handleSubmit)} noValidate>
      <div className="space-y-2">
        <Label htmlFor="plan-upload-file">Файл учебного плана (.osf, .onf)</Label>
        <Input
          key={fileInputKey}
          id="plan-upload-file"
          type="file"
          accept=".osf,.onf"
          aria-invalid={Boolean(errors.file)}
          className={errors.file ? 'border-destructive' : undefined}
          onChange={(event) => {
            const file = event.target.files?.[0] ?? null
            form.setValue('file', file, { shouldValidate: true })
          }}
        />
        <FormError message={errors.file?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="plan-upload-group">
          Группа {groupRequired ? <span className="text-destructive">*</span> : null}
          <span className="ml-1 font-normal text-muted-foreground">
            {groupRequired ? '' : '(необязательно)'}
          </span>
        </Label>
        <Input
          id="plan-upload-group"
          placeholder="Например, Т-101"
          aria-invalid={groupRequired || Boolean(errors.group)}
          className={groupRequired || errors.group ? 'border-destructive' : undefined}
          {...form.register('group')}
        />
        <FormError message={errors.group?.message} />
      </div>

      <Button type="submit" disabled={uploadMutation.isPending}>
        <Upload className="h-4 w-4" />
        {uploadMutation.isPending ? 'Загрузка...' : 'Загрузить план'}
      </Button>
    </form>
  )
}
