import type { ReactNode } from 'react'
import { X } from 'lucide-react'
import type { PlanUploadStatus } from '@/features/plans/plan-upload-types'
import { cn } from '@/shared/lib/utils'
import { Button } from '@/shared/ui/button'

interface PlanUploadFileItemProps {
  fileName: string
  status: { state: PlanUploadStatus; message?: string }
  groupField: ReactNode
  onRemove: () => void
  removeDisabled?: boolean
}

const statusLabels: Record<PlanUploadStatus, string> = {
  ready: 'Ожидает загрузки',
  uploading: 'Загрузка...',
  confirm: 'Ожидает подтверждения',
  success: 'Загружен',
  error: 'Ошибка',
}

const statusClasses: Record<PlanUploadStatus, string> = {
  ready: 'text-muted-foreground',
  uploading: 'text-muted-foreground',
  confirm: 'text-amber-600',
  success: 'text-green-600',
  error: 'text-destructive',
}

/** Строка очереди: имя файла, поле группы, статус и кнопка удаления. */
export function PlanUploadFileItem({
  fileName,
  status,
  groupField,
  onRemove,
  removeDisabled = false,
}: PlanUploadFileItemProps): JSX.Element {
  const statusText =
    status.state === 'error'
      ? `Ошибка: ${status.message ?? 'Не удалось загрузить файл'}`
      : statusLabels[status.state]

  return (
    <li className="flex flex-wrap items-center gap-3 rounded-md border p-3">
      <span className="min-w-0 flex-1 truncate font-medium" title={fileName}>
        {fileName}
      </span>
      <div className="w-full sm:w-40">{groupField}</div>
      <span className={cn('text-sm', statusClasses[status.state])} role="status">
        {statusText}
      </span>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={`Убрать ${fileName}`}
        title="Убрать файл"
        onClick={onRemove}
        disabled={removeDisabled}
      >
        <X className="h-4 w-4" />
      </Button>
    </li>
  )
}
