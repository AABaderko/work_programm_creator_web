import { useState } from 'react'
import { Pencil, Plus } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import type { AuditoriumGroup } from '@/entities/auditorium/types'
import { auditoriumFormSchema, type AuditoriumFormValues } from '@/entities/auditorium/schema'
import { PlanRecordForm } from '@/features/plans/plan-record-form'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/ui/dialog'
interface AuditoriumDialogProps {
  planId: string
  groups: AuditoriumGroup[]
  isPending: boolean
  /** Группа, выбранная по умолчанию при создании из строки группы. */
  defaultGroupId?: string
  /** Задана — диалог редактирования аудитории, иначе создания новой. */
  auditorium?: { id: string; group_id: string | null; name: string }
  onSubmit: (values: AuditoriumFormValues, auditoriumId?: string) => Promise<void>
}
/** Диалог добавления и редактирования аудитории. */
export function AuditoriumDialog({
  groups,
  isPending,
  defaultGroupId,
  auditorium,
  onSubmit,
}: AuditoriumDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const isEdit = auditorium !== undefined
  const handleSubmit = async (values: AuditoriumFormValues): Promise<void> => {
    try {
      await onSubmit(values, auditorium?.id)
      toast.success(isEdit ? 'Аудитория обновлена' : 'Аудитория добавлена')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить аудиторию'))
    }
  }
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        {isEdit ? (
          <Button
            variant="ghost"
            size="icon"
            aria-label={`Редактировать аудиторию ${auditorium.name}`}
          >
            <Pencil className="h-4 w-4" />
          </Button>
        ) : (
          <Button variant="outline" size="sm">
            <Plus className="h-4 w-4" />
            Аудитория
          </Button>
        )}
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Редактировать аудиторию' : 'Новая аудитория'}</DialogTitle>
          <DialogDescription>Выберите группу и укажите наименование аудитории.</DialogDescription>
        </DialogHeader>
        <PlanRecordForm<AuditoriumFormValues>
          fields={[
            {
              name: 'group_id',
              label: 'Группа',
              kind: 'select',
              options: groups.map((group) => ({ value: group.id, label: group.name })),
            },
            { name: 'name', label: 'Наименование аудитории', kind: 'text' },
          ]}
          schema={auditoriumFormSchema}
          defaultValues={{
            group_id: auditorium?.group_id ?? defaultGroupId ?? '',
            name: auditorium?.name ?? '',
          }}
          isSubmitting={isPending}
          submitLabel={isEdit ? 'Сохранить' : 'Создать'}
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
