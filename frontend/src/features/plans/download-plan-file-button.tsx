import { useState } from 'react'
import { Download } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { educationalPlanApi } from '@/entities/educationalPlan/api'
import { downloadBlob } from '@/shared/lib/download-file'
import { Button } from '@/shared/ui/button'

interface DownloadPlanFileButtonProps {
  planId: string
  fileName: string
}

/** Скачивает исходный файл учебного плана, сохранённый при загрузке. */
export function DownloadPlanFileButton({
  planId,
  fileName,
}: DownloadPlanFileButtonProps): JSX.Element {
  const [isDownloading, setIsDownloading] = useState(false)

  const handleClick = async (): Promise<void> => {
    setIsDownloading(true)
    try {
      const content = await educationalPlanApi.downloadFile(planId)
      downloadBlob(content, fileName)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось скачать файл учебного плана'))
    } finally {
      setIsDownloading(false)
    }
  }

  return (
    <Button
      variant="ghost"
      size="icon"
      title="Скачать файл плана"
      aria-label={`Скачать ${fileName}`}
      onClick={handleClick}
      disabled={isDownloading}
    >
      <Download className="h-4 w-4" />
    </Button>
  )
}
