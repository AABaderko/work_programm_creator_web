import { useState, type MouseEvent } from 'react'
import { toast } from 'sonner'
import { Trash2 } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { Button } from '@/shared/ui/button'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/shared/ui/alert-dialog'

interface DeleteDirectoryDialogProps {
  entityLabel: string
  name: string
  successMessage: string
  errorMessage: string
  isPending: boolean
  onConfirm: () => Promise<void>
  ariaLabel: string
}

/** Подтверждение удаления записи справочника (должность, отделение, ЦМК). */
export function DeleteDirectoryDialog({
  entityLabel,
  name,
  successMessage,
  errorMessage,
  isPending,
  onConfirm,
  ariaLabel,
}: DeleteDirectoryDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const titleId = `delete-${entityLabel}-title`

  const handleConfirm = async (event: MouseEvent<HTMLButtonElement>): Promise<void> => {
    event.preventDefault()
    try {
      await onConfirm()
      toast.success(successMessage)
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, errorMessage))
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={setOpen}>
      <AlertDialogTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={ariaLabel}>
          <Trash2 className="h-4 w-4 text-destructive" />
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent aria-labelledby={titleId}>
        <AlertDialogHeader>
          <AlertDialogTitle id={titleId}>Удалить {entityLabel}?</AlertDialogTitle>
          <AlertDialogDescription>
            Запись «{name}» будет удалена. Это действие нельзя отменить.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Отмена</AlertDialogCancel>
          <AlertDialogAction onClick={handleConfirm} disabled={isPending}>
            {isPending ? 'Удаление...' : 'Удалить'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
