import { useRef, useState } from 'react'
import { AlertTriangle, Eye, FileUp, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  useApplySampleContentMutation,
  useUploadWorkProgramSampleMutation,
  useWorkProgramSamplesQuery,
} from '@/entities/workProgram/hooks'
import { workProgramApi } from '@/entities/workProgram/api'
import type { SampleContent, SampleProgram } from '@/entities/workProgram/types'
import { formatDate } from '@/shared/lib/date'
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
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { SampleStatusBadge } from '@/features/samplePrograms/sample-status-badge'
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
export function StepSample({ detail }: WorkProgramStepProps): JSX.Element {
  const inputRef = useRef<HTMLInputElement>(null)
  const samplesQuery = useWorkProgramSamplesQuery(detail.id)
  const uploadMutation = useUploadWorkProgramSampleMutation(detail.id)
  const applyMutation = useApplySampleContentMutation(detail.id)
  const [isPreviewing, setIsPreviewing] = useState<string | null>(null)
  // Контент, выбранный в файле (в файле может быть несколько программ).
  const [pendingContent, setPendingContent] = useState<SampleContent | null>(null)
  const [isConfirmOpen, setIsConfirmOpen] = useState(false)
  const [expandedSample, setExpandedSample] = useState<string | null>(null)
  const handleFile = async (file: File | undefined): Promise<void> => {
    if (!file) return
    try {
      await uploadMutation.mutateAsync(file)
      toast.success('Примерная программа загружена, ИИ обрабатывает файл')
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
  const matchingContents = (sample: SampleProgram): SampleContent[] =>
    sample.contents.filter((content) => content.matches === true)
  const handleConfirmApply = async (): Promise<void> => {
    if (!pendingContent) return
    try {
      await applyMutation.mutateAsync(pendingContent.id)
      toast.success('Данные примерной программы перенесены')
      setPendingContent(null)
      setIsConfirmOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось перенести данные'))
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
              Поддерживаются DOCX, DOC и PDF. После загрузки ИИ извлечёт содержание:
              в файле может быть несколько программ. Обработка продолжится,
              даже если закрыть страницу.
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
            const matches = matchingContents(sample)
            const failed = sample.status === 'failed'
            const processing = sample.status === 'processing'
            const expanded = expandedSample === sample.id
            return (
              <div
                key={sample.id}
                className={`space-y-3 rounded-md border px-4 py-3 ${
                  selected ? 'border-primary bg-primary/5' : ''
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium">{sample.file_name ?? 'Файл'}</p>
                      <SampleStatusBadge status={sample.status} />
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {sample.discipline_code ? `${sample.discipline_code} · ` : ''}
                      {sample.created_by_name ?? '—'} · {formatDate(sample.created_at)}
                      {sample.spec_code ? ` · ${sample.spec_code}` : ''}
                    </p>
                    {failed && sample.ai_error ? (
                      <p className="flex items-start gap-1 text-xs text-destructive">
                        <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0" />
                        {sample.ai_error}
                      </p>
                    ) : null}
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
                    {!sample.contents.length && !failed ? (
                      <span className="text-xs text-muted-foreground">Ждём результат ИИ</span>
                    ) : null}
                    {matches.length > 0 ? (
                      <Button
                        type="button"
                        size="sm"
                        variant={selected ? 'secondary' : 'default'}
                        disabled={applyMutation.isPending}
                        onClick={() => {
                          setExpandedSample(expanded ? null : sample.id)
                          if (sample.contents.length === 1 && !expanded) {
                            // Единственная подходящая программа — сразу к подтверждению.
                            setPendingContent(matches[0] ?? null)
                            setIsConfirmOpen(true)
                          }
                        }}
                      >
                        {selected ? 'Выбрано' : 'Выбрать'}
                      </Button>
                    ) : null}
                  </div>
                </div>
                {expanded && sample.contents.length > 1 ? (
                  <div className="space-y-1 rounded-md bg-muted/50 p-3">
                    <p className="text-xs font-medium text-muted-foreground">
                      В файле несколько программ. Выберите подходящую:
                    </p>
                    {sample.contents.map((content) => (
                      <button
                        key={content.id}
                        type="button"
                        disabled={content.matches !== true}
                        onClick={() => {
                          setPendingContent(content)
                          setIsConfirmOpen(true)
                        }}
                        className={`block w-full rounded px-2 py-1 text-left text-sm disabled:cursor-not-allowed disabled:opacity-60 ${
                          pendingContent?.id === content.id ? 'bg-accent font-medium' : ''
                        }`}
                      >
                        {content.discipline_code ? `${content.discipline_code} · ` : ''}
                        {content.discipline_name}
                        {content.spec_code ? ` (${content.spec_code})` : ''}
                        {content.matches === false ? ' — не соответствует' : ''}
                      </button>
                    ))}
                  </div>
                ) : null}
                {matches.length === 0 && !processing && !failed && sample.contents.length > 0 ? (
                  <p className="text-xs text-muted-foreground">
                    Программы из этого файла не соответствуют дисциплине
                    «{detail.discipline_name}» — их нельзя выбрать здесь, но можно
                    использовать в другой рабочей программе.
                  </p>
                ) : null}
              </div>
            )
          })}
        </div>
      </div>
      <AlertDialog open={isConfirmOpen} onOpenChange={setIsConfirmOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Перенести данные примерной программы?</AlertDialogTitle>
            <AlertDialogDescription>
              В рабочую программу будут перенесены умения и знания, разделы и темы,
              оценочные средства и издания из выбранной примерной программы.
              Всё, что вы ввели в этих разделах самостоятельно, будет заменено.
              Часы останутся из учебного плана.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel
              onClick={() => {
                setPendingContent(null)
                setIsConfirmOpen(false)
              }}
            >
              Отмена
            </AlertDialogCancel>
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault()
                void handleConfirmApply()
              }}
            >
              {applyMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Перенести
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
