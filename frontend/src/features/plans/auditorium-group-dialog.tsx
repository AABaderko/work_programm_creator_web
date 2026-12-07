import { useState } from 'react'
import { Pencil, Plus } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  auditoriumGroupFormSchema,
  type AuditoriumGroupFormValues,
} from '@/entities/auditorium/schema'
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
interface AuditoriumGroupDialogProps {
  isPending: boolean
  /** Задана — диалог редактирования группы, иначе создания новой. */
  group?: { id: string; name: string }
  onSubmit: (values: AuditoriumGroupFormValues, groupId?: string) => Promise<void>
}
/** Диалог создания и редактирования группы аудиторий. */
export function AuditoriumGroupDialog({
  isPending,
  group,
  onSubmit,
}: AuditoriumGroupDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const isEdit = group !== undefined
  const handleSubmit = async (values: AuditoriumGroupFormValues): Promise<void> => {
    try {
      await onSubmit(values, group?.id)
      toast.success(isEdit ? 'Группа обновлена' : 'Группа создана')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить группу'))
    }
  }
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        {isEdit ? (
          <Button variant="ghost" size="icon" aria-label={`Редактировать группу ${group.name}`}>
            <Pencil className="h-4 w-4" />
          </Button>
        ) : (
          <Button>
            <Plus className="h-4 w-4" />
            Добавить группу
          </Button>
        )}
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Редактировать группу' : 'Новая группа аудиторий'}</DialogTitle>
          <DialogDescription>
            Наименование группы берётся из строки с двоеточием в файле плана.
          </DialogDescription>
        </DialogHeader>
        <PlanRecordForm<AuditoriumGroupFormValues>
          fields={[{ name: 'name', label: 'Наименование группы', kind: 'text' }]}
          schema={auditoriumGroupFormSchema}
          defaultValues={{ name: group?.name ?? '' }}
          isSubmitting={isPending}
          submitLabel={isEdit ? 'Сохранить' : 'Создать'}
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
