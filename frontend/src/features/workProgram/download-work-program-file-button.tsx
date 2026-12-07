import { useState } from 'react'
import { Download, Eye } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { workProgramApi } from '@/entities/workProgram/api'
import type { WorkProgramFileKind } from '@/entities/workProgram/types'
import { downloadBlob } from '@/shared/lib/download-file'
import { Button } from '@/shared/ui/button'

const KIND_LABELS: Record<WorkProgramFileKind, string> = {
  docx: 'DOCX',
  pdf: 'PDF',
}

/**
 * Задержка перед освобождением blob-URL открытой вкладки: встроенный
 * просмотрщик PDF должен успеть загрузить файл.
 */
const VIEW_REVOKE_DELAY_MS = 60_000

interface DownloadWorkProgramFileButtonProps {
  workProgramId: string
  kind: WorkProgramFileKind
  fileName: string
}

/** Скачивает сгенерированный файл рабочей программы (DOCX или PDF), PDF можно и просмотреть. */
export function DownloadWorkProgramFileButton({
  workProgramId,
  kind,
  fileName,
}: DownloadWorkProgramFileButtonProps): JSX.Element {
  const [isBusy, setIsBusy] = useState(false)

  const handleClick = async (): Promise<void> => {
    setIsBusy(true)
    try {
      const content = await workProgramApi.downloadFile(workProgramId, kind)
      downloadBlob(content, fileName)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось скачать файл рабочей программы'))
    } finally {
      setIsBusy(false)
    }
  }

  const handleView = async (): Promise<void> => {
    // Вкладку открываем синхронно в обработчике клика: после await браузер
    // может заблокировать всплывающее окно.
    const tab = window.open('about:blank', '_blank')
    if (!tab) {
      toast.error('Разрешите всплывающие окна, чтобы просмотреть файл')
      return
    }
    setIsBusy(true)
    try {
      const content = await workProgramApi.downloadFile(workProgramId, kind)
      const url = URL.createObjectURL(new Blob([content], { type: 'application/pdf' }))
      tab.location.href = url
      setTimeout(() => URL.revokeObjectURL(url), VIEW_REVOKE_DELAY_MS)
    } catch (error) {
      tab.close()
      toast.error(getErrorMessage(error, 'Не удалось открыть файл рабочей программы'))
    } finally {
      setIsBusy(false)
    }
  }

  return (
    <>
      <Button
        variant="outline"
        size="sm"
        onClick={handleClick}
        disabled={isBusy}
        aria-label={`Скачать ${KIND_LABELS[kind]} рабочей программы`}
      >
        <Download className="h-4 w-4" />
        {KIND_LABELS[kind]}
      </Button>
      {kind === 'pdf' ? (
        <Button
          variant="outline"
          size="icon"
          onClick={() => void handleView()}
          disabled={isBusy}
          aria-label={`Просмотреть ${KIND_LABELS[kind]} рабочей программы`}
          title="Просмотреть PDF"
        >
          <Eye className="h-4 w-4" />
        </Button>
      ) : null}
    </>
  )
}
