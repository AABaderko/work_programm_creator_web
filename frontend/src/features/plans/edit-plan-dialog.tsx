import { useState } from 'react'
import { Pencil } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { useUpdateEducationalPlanMutation } from '@/entities/educationalPlan/hooks'
import type { EducationalPlanFormValues } from '@/entities/educationalPlan/schema'
import type {
  EducationalPlan,
  UpdateEducationalPlanRequest,
} from '@/entities/educationalPlan/types'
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

interface EditPlanDialogProps {
  plan: EducationalPlan
}

/** Редактирование метаданных учебного плана. */
export function EditPlanDialog({ plan }: EditPlanDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const updateMutation = useUpdateEducationalPlanMutation()

  const handleSubmit = async (values: EducationalPlanFormValues): Promise<void> => {
    const payload: UpdateEducationalPlanRequest = {
      file_name: values.file_name,
      group_name: values.group_name || null,
      spec_code: values.spec_code,
      spec_name: values.spec_name,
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
      await updateMutation.mutateAsync({ id: plan.id, payload })
      toast.success('Учебный план обновлён')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось обновить учебный план'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Редактировать ${plan.spec_code}`}
          title="Редактировать метаданные плана"
        >
          <Pencil className="h-4 w-4" />
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Редактирование учебного плана</DialogTitle>
          <DialogDescription>{plan.file_name}</DialogDescription>
        </DialogHeader>
        <PlanRecordForm
          fields={planMetadataConfig.fields}
          schema={planMetadataConfig.schema}
          defaultValues={planMetadataConfig.toFormValues(plan)}
          isSubmitting={updateMutation.isPending}
          submitLabel="Сохранить"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
