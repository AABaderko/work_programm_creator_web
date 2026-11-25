import type { MouseEvent } from 'react'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/shared/ui/alert-dialog'

interface ConfirmPlanUpdateDialogProps {
  open: boolean
  fileNames: string[]
  onConfirm: () => Promise<void>
  onCancel: () => void
}

/** Запрос подтверждения замены содержимого уже загруженного учебного плана. */
export function ConfirmPlanUpdateDialog({
  open,
  fileNames,
  onConfirm,
  onCancel,
}: ConfirmPlanUpdateDialogProps): JSX.Element {
  const handleConfirm = async (event: MouseEvent<HTMLButtonElement>): Promise<void> => {
    event.preventDefault()
    await onConfirm()
  }

  return (
    <AlertDialog
      open={open}
      onOpenChange={(nextOpen) => {
        if (!nextOpen) onCancel()
      }}
    >
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Обновить учебный план?</AlertDialogTitle>
          <AlertDialogDescription>
            {fileNames.length === 1
              ? `Файл ${fileNames[0]} уже загружен.`
              : `Файлы уже загружены: ${fileNames.join(', ')}.`}{' '}
            Текущая версия уйдёт в архив, а из файла будет создана новая.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel type="button">Отмена</AlertDialogCancel>
          <AlertDialogAction type="button" onClick={handleConfirm}>
            Обновить
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
