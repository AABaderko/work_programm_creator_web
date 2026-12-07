import { useRef, useState } from 'react'
import { Eye, FileUp, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  useUploadWorkProgramSampleMutation,
  useWorkProgramSamplesQuery,
} from '@/entities/workProgram/hooks'
import { workProgramApi } from '@/entities/workProgram/api'
import type { SampleProgram } from '@/entities/workProgram/types'
import { formatDate } from '@/shared/lib/date'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Spinner } from '@/shared/ui/spinner'
import type { WorkProgramStepProps } from './types'

function openSamplePdf(sample: SampleProgram): Promise<void> {
  return workProgramApi.downloadSample(sample.id, 'preview').then((blob) => {
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
  })
}

/** Этап 2: загрузка примерной программы и выбор ранее загруженного файла. */
export function StepSample({ detail, save }: WorkProgramStepProps): JSX.Element {
  const inputRef = useRef<HTMLInputElement>(null)
  const samplesQuery = useWorkProgramSamplesQuery(detail.id)
  const uploadMutation = useUploadWorkProgramSampleMutation(detail.id)
  const [isPreviewing, setIsPreviewing] = useState<string | null>(null)

  const handleFile = async (file: File | undefined): Promise<void> => {
    if (!file) return
    try {
      await uploadMutation.mutateAsync(file)
      toast.success('Примерная программа загружена')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось загрузить файл'))
    } finally {
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const handlePreview = async (sample: SampleProgram): Promise<void> => {
    setIsPreviewing(sample.id)
    try {
      await openSamplePdf(sample)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось открыть PDF-превью'))
    } finally {
      setIsPreviewing(null)
    }
  }

  const samples = samplesQuery.data?.items ?? []

  return (
    <div className="space-y-6">
      <div className="rounded-md border border-dashed p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-medium">Загрузить примерную рабочую программу</p>
            <p className="text-sm text-muted-foreground">
              Поддерживаются DOCX, DOC и PDF. Для DOCX автоматически создаётся PDF-превью.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Input
              ref={inputRef}
              type="file"
              accept=".doc,.docx,.pdf"
              aria-label="Файл примерной программы"
              className="max-w-xs"
              onChange={(event) => void handleFile(event.target.files?.[0])}
            />
            <Button
              type="button"
              variant="outline"
              onClick={() => inputRef.current?.click()}
              disabled={uploadMutation.isPending}
            >
              {uploadMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <FileUp className="h-4 w-4" />
              )}
              Загрузить
            </Button>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <h3 className="text-sm font-semibold">Ранее загруженные примерные программы</h3>
        {samplesQuery.isPending ? <Spinner label="Ищем подходящие файлы..." /> : null}
        {samples.length === 0 && !samplesQuery.isPending ? (
          <div className="rounded-md border border-dashed p-6 text-center text-sm text-muted-foreground">
            Для этой дисциплины пока нет загруженных примерных программ.
          </div>
        ) : null}
        <div className="space-y-2">
          {samples.map((sample) => {
            const selected = detail.sample_program?.id === sample.id
            return (
              <div
                key={sample.id}
                className={`flex flex-wrap items-center justify-between gap-3 rounded-md border px-4 py-3 ${
                  selected ? 'border-primary bg-primary/5' : ''
                }`}
              >
                <div className="min-w-0 space-y-1">
                  <p className="font-medium">{sample.file_name ?? 'Файл'}</p>
                  <p className="text-xs text-muted-foreground">
                    {sample.discipline_code ? `${sample.discipline_code} · ` : ''}
                    {sample.created_by_name ?? '—'} · {formatDate(sample.created_at)}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {sample.has_preview_pdf ? (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => void handlePreview(sample)}
                      disabled={isPreviewing === sample.id}
                    >
                      {isPreviewing === sample.id ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Eye className="h-4 w-4" />
                      )}
                      PDF
                    </Button>
                  ) : null}
                  <Button
                    type="button"
                    size="sm"
                    variant={selected ? 'secondary' : 'default'}
                    disabled={selected}
                    onClick={() => save({ sample_program_id: sample.id })}
                  >
                    {selected ? 'Выбрано' : 'Выбрать'}
                  </Button>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
