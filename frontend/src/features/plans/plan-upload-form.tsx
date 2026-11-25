import { useRef, useState } from 'react'
import { zodResolver } from '@hookform/resolvers/zod'
import { Check, Upload } from 'lucide-react'
import { useFieldArray, useForm } from 'react-hook-form'
import { getErrorMessage } from '@/api/errors'
import { useImportEducationalPlanMutation } from '@/entities/educationalPlan/hooks'
import { groupFromFileName } from '@/entities/educationalPlan/lib/group-from-file-name'
import { PLAN_UPDATE_CONFIRMATION_REQUIRED } from '@/entities/educationalPlan/lib/plan-update-confirmation'
import {
  planUploadQueueSchema,
  type PlanUploadQueueFormValues,
} from '@/entities/educationalPlan/schema'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { ConfirmPlanUpdateDialog } from '@/features/plans/confirm-plan-update-dialog'
import { PlanUploadFileItem } from '@/features/plans/plan-upload-file-item'
import type { PlanUploadFileStatus, PlanUploadStatus } from '@/features/plans/plan-upload-types'
import { cn } from '@/shared/lib/utils'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

interface PlanUploadFormProps {
  onUploaded?: (plan: EducationalPlan) => void
}

interface PendingUpdate {
  id: string
  fileName: string
  item: PlanUploadQueueFormValues['items'][number]
}

function isFinishedState(state: PlanUploadStatus | undefined): boolean {
  return state === 'success' || state === 'error'
}

/** Очередь загрузки .osf/.onf: drag & drop, несколько файлов, статусы и завершение. */
export function PlanUploadForm({ onUploaded }: PlanUploadFormProps): JSX.Element {
  const [dragging, setDragging] = useState(false)
  const [statuses, setStatuses] = useState<Record<string, PlanUploadFileStatus>>({})
  const [pendingUpdates, setPendingUpdates] = useState<PendingUpdate[]>([])
  const fileInputRef = useRef<HTMLInputElement>(null)
  const uploadMutation = useImportEducationalPlanMutation()

  const form = useForm<PlanUploadQueueFormValues>({
    resolver: zodResolver(planUploadQueueSchema),
    defaultValues: { items: [] },
  })
  const { fields, append, remove } = useFieldArray({ control: form.control, name: 'items' })
  const errors = form.formState.errors

  const isUploading = fields.some((field) => statuses[field.id]?.state === 'uploading')
  const busy = isUploading || pendingUpdates.length > 0
  const finished =
    fields.length > 0 && fields.every((field) => isFinishedState(statuses[field.id]?.state))

  const setStatus = (id: string, status: PlanUploadFileStatus): void => {
    setStatuses((current) => ({ ...current, [id]: status }))
  }

  const addFiles = (files: FileList | File[]): void => {
    const incoming = Array.from(files)
    if (incoming.length === 0) return
    append(incoming.map((file) => ({ file, group: groupFromFileName(file.name) })))
  }

  const handleRemove = (index: number, id: string): void => {
    if (busy) return
    remove(index)
    setStatuses((current) => {
      const next = { ...current }
      delete next[id]
      return next
    })
  }

  const uploadItem = async (
    item: PlanUploadQueueFormValues['items'][number],
    id: string,
    confirmUpdate: boolean,
  ): Promise<PendingUpdate | null> => {
    setStatus(id, { state: 'uploading' })
    try {
      const plan = await uploadMutation.mutateAsync({
        file: item.file,
        group: (item.group ?? '').trim() || undefined,
        file_changed_at: new Date(item.file.lastModified).toISOString(),
        confirm_update: confirmUpdate,
      })
      setStatus(id, { state: 'success' })
      onUploaded?.(plan)
      return null
    } catch (error) {
      const message = getErrorMessage(error, 'Не удалось загрузить учебный план')
      if (!confirmUpdate && message === PLAN_UPDATE_CONFIRMATION_REQUIRED) {
        setStatus(id, { state: 'confirm', message })
        return { id, fileName: item.file.name, item }
      }
      setStatus(id, { state: 'error', message })
      return null
    }
  }

  const handleSubmit = form.handleSubmit(async (values) => {
    if (finished) {
      form.reset({ items: [] })
      setStatuses({})
      setPendingUpdates([])
      return
    }

    const conflicts: PendingUpdate[] = []
    for (const [index, item] of values.items.entries()) {
      const id = fields[index]?.id
      if (!id || statuses[id]?.state === 'success') continue
      const conflict = await uploadItem(item, id, false)
      if (conflict) conflicts.push(conflict)
    }
    if (conflicts.length > 0) setPendingUpdates(conflicts)
  })

  const cancelUpdates = (): void => {
    for (const pending of pendingUpdates) {
      setStatus(pending.id, { state: 'error', message: 'Обновление отменено' })
    }
    setPendingUpdates([])
  }

  const confirmUpdates = async (): Promise<void> => {
    const updates = pendingUpdates
    setPendingUpdates([])
    for (const pending of updates) {
      const conflict = await uploadItem(pending.item, pending.id, true)
      if (conflict) {
        setStatus(pending.id, { state: 'error', message: 'Не удалось обновить учебный план' })
      }
    }
  }

  return (
    <form className="space-y-4" onSubmit={handleSubmit} noValidate>
      <div
        role="group"
        aria-label="Область загрузки файлов"
        onDragOver={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragLeave={(event) => {
          event.preventDefault()
          setDragging(false)
        }}
        onDrop={(event) => {
          event.preventDefault()
          setDragging(false)
          addFiles(event.dataTransfer.files)
        }}
        className={cn(
          'flex flex-col gap-3 rounded-md border border-dashed p-6 transition-colors',
          fields.length === 0 ? 'items-center text-center' : 'items-stretch',
          dragging ? 'border-primary bg-accent/50' : 'border-muted-foreground/40',
        )}
      >
        {fields.length === 0 ? (
          <>
            <Upload className="h-8 w-8 text-muted-foreground" />
            <div className="space-y-1">
              <p className="text-sm font-medium">Перетащите файлы .osf или .onf сюда</p>
              <p className="text-sm text-muted-foreground">Можно выбрать несколько файлов</p>
            </div>
          </>
        ) : (
          <ul className="space-y-2" aria-label="Список файлов">
            {fields.map((field, index) => {
              const status = statuses[field.id] ?? { state: 'ready' as const }
              const fieldId = `plan-upload-group-${field.id}`
              return (
                <PlanUploadFileItem
                  key={field.id}
                  fileName={field.file.name}
                  status={status}
                  onRemove={() => handleRemove(index, field.id)}
                  removeDisabled={busy}
                  groupField={
                    <div className="flex items-center gap-2">
                      <Label htmlFor={fieldId} className="shrink-0 text-xs text-muted-foreground">
                        Группа
                        <span className="sr-only"> для {field.file.name}</span>
                      </Label>
                      <Input
                        id={fieldId}
                        placeholder="Например, 956"
                        aria-invalid={status.state === 'error'}
                        disabled={busy || status.state === 'success'}
                        {...form.register(`items.${index}.group`)}
                      />
                    </div>
                  }
                />
              )
            })}
          </ul>
        )}
        <FormError message={errors.items?.root?.message} />
      </div>

      <Input
        ref={fileInputRef}
        type="file"
        multiple
        accept=".osf,.onf"
        aria-label="Файлы учебных планов"
        className="sr-only"
        onChange={(event) => {
          addFiles(event.target.files ?? [])
          event.target.value = ''
        }}
      />

      <div className="flex items-center gap-3">
        <Button
          type="button"
          variant="outline"
          onClick={() => fileInputRef.current?.click()}
          disabled={busy}
        >
          <Upload className="h-4 w-4" />
          Выбрать файлы
        </Button>
        <Button type="submit" disabled={fields.length === 0 || busy}>
          {finished ? <Check className="h-4 w-4" /> : <Upload className="h-4 w-4" />}
          {finished ? 'Завершить' : isUploading ? 'Загрузка...' : 'Загрузить'}
        </Button>
        {fields.length > 0 && !finished ? (
          <span className="text-sm text-muted-foreground">Файлов: {fields.length}</span>
        ) : null}
      </div>

      <ConfirmPlanUpdateDialog
        open={pendingUpdates.length > 0}
        fileNames={pendingUpdates.map((pending) => pending.fileName)}
        onConfirm={confirmUpdates}
        onCancel={cancelUpdates}
      />
    </form>
  )
}
