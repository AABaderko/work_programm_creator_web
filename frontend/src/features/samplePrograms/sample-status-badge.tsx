import { CheckCircle2, Loader2, XCircle } from 'lucide-react'
import type { SampleStatus } from '@/entities/workProgram/types'
import { Badge } from '@/shared/ui/badge'
/** Статус обработки примерной программы ИИ. */
export function SampleStatusBadge({ status }: { status: SampleStatus }): JSX.Element {
  if (status === 'processing') {
    return (
      <Badge variant="secondary" className="gap-1">
        <Loader2 className="h-3 w-3 animate-spin" />
        ИИ обрабатывает файл
      </Badge>
    )
  }
  if (status === 'failed') {
    return (
      <Badge variant="destructive" className="gap-1">
        <XCircle className="h-3 w-3" />
        Ошибка обработки
      </Badge>
    )
  }
  return (
    <Badge variant="success" className="gap-1">
      <CheckCircle2 className="h-3 w-3" />
      Обработано ИИ
    </Badge>
  )
}
