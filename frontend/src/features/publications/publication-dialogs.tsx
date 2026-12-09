import { useState } from 'react'
import { toast } from 'sonner'
import { Pencil, Plus } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import {
  useCreatePublicationMutation,
  useUpdatePublicationMutation,
} from '@/entities/publication/hooks'
import type { Publication } from '@/entities/publication/types'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/ui/dialog'
import {
  EMPTY_PUBLICATION_VALUES,
  PublicationForm,
  publicationToFormValues,
} from './publication-form'

interface CreatePublicationDialogProps {
  onCreated?: (publication: Publication) => void
  label?: string
  variant?: 'default' | 'outline' | 'secondary'
  size?: 'default' | 'sm'
}

/** Диалог добавления источника в справочник изданий. */
export function CreatePublicationDialog({
  onCreated,
  label = 'Добавить источник',
  variant = 'default',
  size = 'default',
}: CreatePublicationDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const createMutation = useCreatePublicationMutation()

  const handleSubmit = async (values: Parameters<typeof createMutation.mutateAsync>[0]) => {
    try {
      const publication = await createMutation.mutateAsync(values)
      toast.success('Источник добавлен в справочник')
      setOpen(false)
      onCreated?.(publication)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось добавить источник'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant={variant} size={size}>
          <Plus className="h-4 w-4" />
          {label}
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Новый источник</DialogTitle>
          <DialogDescription>
            Заполните области описания по ГОСТ Р 7.0.100-2018 — готовая ссылка соберётся
            автоматически.
          </DialogDescription>
        </DialogHeader>
        <PublicationForm
          defaultValues={EMPTY_PUBLICATION_VALUES}
          isSubmitting={createMutation.isPending}
          submitLabel="Добавить"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}

interface EditPublicationDialogProps {
  publication: Publication
}

/** Диалог изменения источника справочника. */
export function EditPublicationDialog({
  publication,
}: EditPublicationDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const updateMutation = useUpdatePublicationMutation(publication.id)

  const handleSubmit = async (values: Parameters<typeof updateMutation.mutateAsync>[0]) => {
    try {
      await updateMutation.mutateAsync(values)
      toast.success('Источник обновлён')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось изменить источник'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={`Изменить источник «${publication.title}»`}>
          <Pencil className="h-4 w-4" />
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Изменить источник</DialogTitle>
          <DialogDescription>
            Ссылка в списке литературы обновится после изменения полей.
          </DialogDescription>
        </DialogHeader>
        <PublicationForm
          defaultValues={publicationToFormValues(publication)}
          isSubmitting={updateMutation.isPending}
          submitLabel="Сохранить"
          onCancel={() => setOpen(false)}
          onSubmit={handleSubmit}
        />
      </DialogContent>
    </Dialog>
  )
}
