import { useRef } from 'react'
import { Download, FileText, Upload } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { templatesApi } from '@/entities/templates/api'
import {
  useTemplatesQuery,
  useUploadTemplateFileMutation,
} from '@/entities/templates/hooks'
import {
  TEMPLATE_GROUP_LABELS,
  TEMPLATE_GROUP_ORDER,
  type DocumentTemplate,
  type TemplateGroup,
} from '@/entities/templates/types'
import { formatDateTime } from '@/shared/lib/date'
import { downloadBlob } from '@/shared/lib/download-file'
import { Button } from '@/shared/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

interface TemplatesListProps {
  canManage: boolean
}

function formatFileSize(size: number): string {
  if (size < 1024) return `${size} Б`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} КБ`
  return `${(size / (1024 * 1024)).toFixed(1)} МБ`
}

function TemplateRow({ template, canManage }: { template: DocumentTemplate; canManage: boolean }) {
  const inputRef = useRef<HTMLInputElement>(null)
  const uploadMutation = useUploadTemplateFileMutation()

  const handleDownload = async (): Promise<void> => {
    if (!template.file) return
    try {
      const content = await templatesApi.downloadFile(template.id)
      downloadBlob(content, template.file.original_name)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось скачать шаблон'))
    }
  }

  const handleUpload = async (file: File | undefined): Promise<void> => {
    if (!file) return
    try {
      await uploadMutation.mutateAsync({ templateId: template.id, file })
      toast.success(`Шаблон «${template.name}» обновлён`)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось загрузить шаблон'))
    }
  }

  return (
    <div
      className="flex flex-wrap items-center justify-between gap-3 rounded-md border p-4"
      data-testid={`template-row-${template.code}`}
    >
      <div className="min-w-0">
        <p className="flex items-center gap-2 font-medium">
          <FileText className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
          {template.name}
        </p>
        {template.description ? (
          <p className="mt-1 text-sm text-muted-foreground">{template.description}</p>
        ) : null}
        <p className="mt-1 text-sm text-muted-foreground">
          {template.file
            ? `Файл: ${template.file.original_name} · ${formatFileSize(template.file.size)} · загружен ${formatDateTime(template.file.uploaded_at)}`
            : 'Файл не загружен'}
        </p>
      </div>
      <div className="flex shrink-0 items-center gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={!template.file}
          onClick={() => void handleDownload()}
          aria-label={`Скачать шаблон «${template.name}»`}
        >
          <Download className="h-4 w-4" />
          Скачать
        </Button>
        {canManage ? (
          <>
            <input
              ref={inputRef}
              type="file"
              accept=".docx"
              className="hidden"
              aria-label={`Файл шаблона «${template.name}»`}
              onChange={(event) => {
                void handleUpload(event.target.files?.[0])
                event.target.value = ''
              }}
            />
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={uploadMutation.isPending}
              onClick={() => inputRef.current?.click()}
              aria-label={`Загрузить свою версию шаблона «${template.name}»`}
            >
              <Upload className="h-4 w-4" />
              {uploadMutation.isPending ? 'Загрузка...' : 'Загрузить свою версию'}
            </Button>
          </>
        ) : null}
      </div>
    </div>
  )
}

function TemplateGroupCard({
  group,
  templates,
  canManage,
}: {
  group: TemplateGroup
  templates: DocumentTemplate[]
  canManage: boolean
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-xl">{TEMPLATE_GROUP_LABELS[group]}</CardTitle>
        <CardDescription>
          {templates.length > 0
            ? `Шаблонов: ${templates.length}`
            : 'Пока нет шаблонов в этой группе — новые виды добавляются в backend'}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {templates.map((template) => (
          <TemplateRow key={template.id} template={template} canManage={canManage} />
        ))}
      </CardContent>
    </Card>
  )
}

/** Раздел «Шаблоны»: скачивание и загрузка файлов предопределённых шаблонов. */
export function TemplatesList({ canManage }: TemplatesListProps): JSX.Element {
  const templatesQuery = useTemplatesQuery()
  const templates = templatesQuery.data?.items ?? []

  return (
    <div className="space-y-6">
      {templatesQuery.isPending ? <Spinner label="Загружаем шаблоны..." /> : null}
      {templatesQuery.isError ? (
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          Не удалось загрузить шаблоны
        </div>
      ) : null}
      {templatesQuery.data
        ? TEMPLATE_GROUP_ORDER.map((group) => (
            <TemplateGroupCard
              key={group}
              group={group}
              templates={templates.filter((template) => template.group === group)}
              canManage={canManage}
            />
          ))
        : null}
    </div>
  )
}
