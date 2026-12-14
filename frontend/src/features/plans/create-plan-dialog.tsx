import { useState } from 'react'
import { Plus } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { useCreateEducationalPlanMutation } from '@/entities/educationalPlan/hooks'
import type { EducationalPlanFormValues } from '@/entities/educationalPlan/schema'
import type { CreateEducationalPlanRequest } from '@/entities/educationalPlan/types'
import { PlanRecordForm } from '@/features/plans/plan-record-form'
import { planMetadataConfig } from '@/features/plans/plan-metadata-config'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/ui/dialog'

/** Ручное создание учебного плана (без загрузки файла). */
export function CreatePlanDialog(): JSX.Element {
  const [open, setOpen] = useState(false)
  const createMutation = useCreateEducationalPlanMutation()

  const handleSubmit = async (values: EducationalPlanFormValues): Promise<void> => {
    const payload: CreateEducationalPlanRequest = {
      file_name: values.file_name,
      group_name: values.group_name || null,
      spec_code: values.spec_code,
      spec_name: values.spec_name,
      fgos_version: '4',
      document_type: values.document_type,
      program_kind: values.program_kind,
      ed_form: values.ed_form,
      year_begin: Number(values.year_begin),
      fgos_number: values.fgos_number || null,
      fgos_date: values.fgos_date || null,
      ratif_number: values.ratif_number || null,
      ratif_date: values.ratif_date || null,
      ratif_name: values.ratif_name || null,
      changed_at: values.changed_at ? new Date(values.changed_at).toISOString() : null,
    }
    try {
      await createMutation.mutateAsync(payload)
      toast.success('Учебный план создан')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось создать учебный план'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline">
          <Plus className="h-4 w-4" />
          Создать вручную
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Новый учебный план</DialogTitle>
          <DialogDescription>Метаданные плана можно заполнить вручную.</DialogDescription>
        </DialogHeader>
        <PlanRecordForm
          fields={planMetadataConfig.fields}
          schema={planMetadataConfig.schema}
          defaultValues={planMetadataConfig.emptyValues}
          isSubmitting={createMutation.isPending}
          submitLabel="Создать"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
