import { useState } from 'react'
import { Eye, FileDown, Loader2, Search, Trash2 } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { useMeQuery } from '@/entities/session/hooks'
import { isPrivileged } from '@/entities/user/lib/permissions'
import {
  useAllSamplesQuery,
  useDeleteSampleMutation,
} from '@/entities/workProgram/hooks'
import { workProgramApi } from '@/entities/workProgram/api'
import type { SampleProgram } from '@/entities/workProgram/types'
import { formatDateTime } from '@/shared/lib/date'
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
import { Card, CardContent } from '@/shared/ui/card'
import { Input } from '@/shared/ui/input'
import { SampleStatusBadge } from '@/features/samplePrograms/sample-status-badge'
import { SampleContentsDialog } from '@/features/samplePrograms/sample-contents-dialog'
import { Spinner } from '@/shared/ui/spinner'
function openSampleFile(sampleId: string, kind: 'file' | 'preview'): Promise<void> {
  return workProgramApi.downloadSample(sampleId, kind).then((blob) => {
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    if (kind === 'file') link.download = ''
    else link.target = '_blank'
    link.rel = 'noopener noreferrer'
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 60_000)
  })
}
/** Страница «Примерные рабочие программы»: все загруженные файлы и данные ИИ. */
export function SampleProgramsList(): JSX.Element {
  const [searchParams, setSearchParams] = useSearchParams()
  const search = searchParams.get('search') ?? ''
  const [searchDraft, setSearchDraft] = useState(search)
  const meQuery = useMeQuery()
  const user = meQuery.data
  // Чужие примерные программы можно смотреть, но удалять — только свою
  // или привилегированной роли (администратор, менеджер).
  const canDelete = (sample: SampleProgram): boolean =>
    isPrivileged(user) || (user !== undefined && sample.created_by_id === user.id)
  const samplesQuery = useAllSamplesQuery(search)
  const deleteMutation = useDeleteSampleMutation()
  const [contentsSample, setContentsSample] = useState<SampleProgram | null>(null)
  const [contentsId, setContentsId] = useState<string | null>(null)
  const [deleting, setDeleting] = useState<SampleProgram | null>(null)
  const [isDeletingOpen, setIsDeletingOpen] = useState(false)
  const [downloading, setDownloading] = useState<string | null>(null)
  const openContents = (sample: SampleProgram): void => {
    setContentsSample(sample)
    setContentsId(sample.contents[0]?.id ?? null)
  }
  const handleDownload = async (sample: SampleProgram, kind: 'file' | 'preview'): Promise<void> => {
    setDownloading(sample.id)
    try {
      await openSampleFile(sample.id, kind)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось скачать файл'))
    } finally {
      setDownloading(null)
    }
  }
  const handleDelete = async (): Promise<void> => {
    if (!deleting) return
    try {
      await deleteMutation.mutateAsync(deleting.id)
      toast.success('Примерная программа удалена')
      setDeleting(null)
      setIsDeletingOpen(false)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось удалить примерную программу'))
    }
  }
  const samples = samplesQuery.data?.items ?? []
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Примерные рабочие программы</h1>
        <p className="mt-1 text-muted-foreground">
          Все загруженные файлы: содержимое, извлечённое ИИ, можно посмотреть и скачать.
          Удалить можно свою запись; чужие удаляют администраторы и менеджеры.
        </p>
      </div>
      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={searchDraft}
          placeholder="Поиск по дисциплине или коду..."
          className="pl-9"
          aria-label="Поиск примерных программ"
          onChange={(event) => {
            setSearchDraft(event.target.value)
            setSearchParams(event.target.value ? { search: event.target.value } : {})
          }}
        />
      </div>
      <Card>
        <CardContent className="p-0">
          {samplesQuery.isPending ? (
            <div className="p-6">
              <Spinner label="Загружаем список..." />
            </div>
          ) : samples.length === 0 ? (
            <div className="p-6 text-center text-sm text-muted-foreground">
              {search
                ? 'Ничего не найдено по запросу.'
                : 'Ещё нет загруженных примерных программ. Загрузите их на этапе 2 любой рабочей программы.'}
            </div>
          ) : (
            <ul className="divide-y">
              {samples.map((sample) => (
                <li key={sample.id} className="space-y-2 px-4 py-3">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="font-medium">{sample.file_name ?? 'Файл'}</p>
                        <SampleStatusBadge status={sample.status} />
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {sample.discipline_code ? `${sample.discipline_code} · ` : ''}
                        {sample.discipline_name}
                        {sample.spec_code ? ` · ${sample.spec_code}` : ''}
                      </p>
                      {sample.status === 'failed' && sample.ai_error ? (
                        <p className="text-xs text-destructive">{sample.ai_error}</p>
                      ) : null}
                      <p className="text-xs text-muted-foreground">
                        {sample.created_by_name ?? '—'} · {formatDateTime(sample.created_at)}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {sample.contents.length > 0 ? (
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => openContents(sample)}
                        >
                          Содержимое
                        </Button>
                      ) : null}
                      {sample.has_preview_pdf ? (
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => void handleDownload(sample, 'preview')}
                          disabled={downloading === sample.id}
                        >
                          {downloading === sample.id ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            <Eye className="h-4 w-4" />
                          )}
                          Просмотр
                        </Button>
                      ) : null}
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => void handleDownload(sample, 'file')}
                        disabled={downloading === sample.id}
                      >
                        {downloading === sample.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <FileDown className="h-4 w-4" />
                        )}
                        Скачать
                      </Button>
                      {canDelete(sample) ? (
                        <Button
                          type="button"
                          size="sm"
                          variant="destructive"
                          onClick={() => {
                            setDeleting(sample)
                            setIsDeletingOpen(true)
                          }}
                          disabled={deleteMutation.isPending}
                        >
                          <Trash2 className="h-4 w-4" />
                          Удалить
                        </Button>
                      ) : null}
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
      <SampleContentsDialog
        key={contentsSample?.id ?? 'none'}
        sample={contentsSample}
        initialContentId={contentsId}
        onOpenChange={(open) => {
          if (!open) {
            setContentsSample(null)
            setContentsId(null)
          }
        }}
      />
      <AlertDialog open={isDeletingOpen} onOpenChange={setIsDeletingOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Удалить примерную программу?</AlertDialogTitle>
            <AlertDialogDescription>
              Файл «{deleting?.file_name ?? ''}» и всё извлечённое ИИ содержимое будут
              удалены безвозвратно. Рабочие программы, выбравшие эту запись, потеряют
              ссылку, но уже перенесённые данные останутся.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel
              onClick={() => {
                setDeleting(null)
                setIsDeletingOpen(false)
              }}
            >
              Отмена
            </AlertDialogCancel>
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault()
                void handleDelete()
              }}
            >
              {deleteMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Удалить
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
