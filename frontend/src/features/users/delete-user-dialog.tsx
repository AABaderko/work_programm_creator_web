import { useState, type MouseEvent } from 'react'
import { toast } from 'sonner'
import { Trash2 } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useDeleteUserMutation } from '@/entities/user/hooks'
import type { User } from '@/entities/user/types'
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

export function DeleteUserDialog({ user }: { user: User }): JSX.Element {
  const [open, setOpen] = useState(false)
  const deleteMutation = useDeleteUserMutation()

  const handleDelete = async (event: MouseEvent<HTMLButtonElement>): Promise<void> => {
    event.preventDefault()
    try {
      await deleteMutation.mutateAsync(user.id)
      toast.success('Пользователь удалён')
      setOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось удалить пользователя'))
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={setOpen}>
      <AlertDialogTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={`Удалить ${user.login}`}>
          <Trash2 className="h-4 w-4 text-destructive" />
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Удалить пользователя?</AlertDialogTitle>
          <AlertDialogDescription>
            Пользователь «{user.login}» будет удалён. Это действие нельзя отменить.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Отмена</AlertDialogCancel>
          <AlertDialogAction onClick={handleDelete} disabled={deleteMutation.isPending}>
            {deleteMutation.isPending ? 'Удаление...' : 'Удалить'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
