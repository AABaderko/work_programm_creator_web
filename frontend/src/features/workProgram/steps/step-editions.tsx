import { useEffect, useMemo, useState } from 'react'
import { X } from 'lucide-react'
import { usePublicationsQuery } from '@/entities/publication/hooks'
import type { Publication } from '@/entities/publication/types'
import { type EditionCategory, type WorkProgramEditionWrite } from '@/entities/workProgram/types'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Spinner } from '@/shared/ui/spinner'
import { AttachPublicationDialog } from '@/features/publications/attach-publication-dialog'
import type { WorkProgramStepProps } from './types'

const EMPTY_ERROR = 'Выберите хотя бы одно издание из справочника'

/** Строка этапа: прикреплённый источник и его дата обращения. */
interface AttachedEdition {
  publication_id: string
  access_date: string | null
  category: EditionCategory
  kind: Publication['kind']
  title: string
  reference: string
}

/** Группы источников этапа 7: основные и дополнительные. */
const EDITION_GROUPS: Array<{
  category: EditionCategory
  title: string
  emptyText: string
}> = [
  {
    category: 'main',
    title: 'Основные источники',
    emptyText: 'Источники не прикреплены. Нажмите «Добавить источник».',
  },
  {
    category: 'additional',
    title: 'Дополнительные источники',
    emptyText: 'Дополнительные источники не прикреплены. Нажмите «Добавить источник».',
  },
]

/** Этап 7: прикреплённые источники (основные и дополнительные) и даты обращения. */
export function StepEditions({ detail, save, reportErrors }: WorkProgramStepProps): JSX.Element {
  const publicationsQuery = usePublicationsQuery({ limit: 500 })
  // Локальный список — источник истины после монтирования, как в EditableTextList.
  const [rows, setRows] = useState<WorkProgramEditionWrite[]>(
    detail.editions.map((edition) => ({
      publication_id: edition.publication_id,
      access_date: edition.access_date,
      category: edition.category,
    })),
  )
  const [createdPublications, setCreatedPublications] = useState<Publication[]>([])

  const publicationsById = useMemo(() => {
    const items: Publication[] = [...createdPublications, ...(publicationsQuery.data?.items ?? [])]
    return new Map(items.map((publication) => [publication.id, publication]))
  }, [createdPublications, publicationsQuery.data])

  const attached = useMemo<AttachedEdition[]>(
    () =>
      rows
        .map((row) => {
          const publication = publicationsById.get(row.publication_id)
          if (!publication) return null
          return {
            publication_id: row.publication_id,
            access_date: row.access_date,
            category: row.category,
            kind: publication.kind,
            title: publication.title,
            reference: publication.reference,
          }
        })
        .filter((edition): edition is AttachedEdition => Boolean(edition)),
    [rows, publicationsById],
  )

  useEffect(() => {
    const errors: string[] = []
    if (!attached.some((edition) => edition.category === 'main')) {
      errors.push(EMPTY_ERROR)
    }
    for (const edition of attached) {
      if (edition.kind === 'electronic' && !edition.access_date) {
        errors.push(`Укажите дату обращения для источника «${edition.title}»`)
      }
    }
    reportErrors(errors)
  }, [attached, reportErrors])

  const saveRows = (next: WorkProgramEditionWrite[]): void => {
    setRows(next)
    save({ editions: next })
  }

  const attach = (publicationId: string, category: EditionCategory): void => {
    if (rows.some((row) => row.publication_id === publicationId && row.category === category)) {
      return
    }
    saveRows([...rows, { publication_id: publicationId, access_date: null, category }])
  }

  const attachCreated = (publication: Publication, category: EditionCategory): void => {
    setCreatedPublications((current) => [
      publication,
      ...current.filter((item) => item.id !== publication.id),
    ])
    attach(publication.id, category)
  }

  const detach = (publicationId: string, category: EditionCategory): void => {
    saveRows(
      rows.filter((row) => !(row.publication_id === publicationId && row.category === category)),
    )
  }

  const setAccessDate = (publicationId: string, category: EditionCategory, value: string): void => {
    saveRows(
      rows.map((row) =>
        row.publication_id === publicationId && row.category === category
          ? { ...row, access_date: value === '' ? null : value }
          : row,
      ),
    )
  }

  if (publicationsQuery.isPending) {
    return <Spinner label="Загрузка справочника изданий..." />
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Прикрепите источники из справочника печатных и электронных изданий или создайте новый. Для
        электронных источников дату обращения нужно указать здесь — она относится к программе, а не
        к общему источнику. Дополнительные источники попадают в документ отдельной главой. В списке
        литературы источники упорядочиваются по ГОСТ и нумеруются автоматически.
      </p>
      {EDITION_GROUPS.map((group) => {
        const groupEditions = attached.filter((edition) => edition.category === group.category)
        const groupRows = rows.filter((row) => row.category === group.category)
        return (
          <section key={group.category} className="space-y-2" aria-label={group.title}>
            <h3 className="text-sm font-medium">{group.title}</h3>
            {groupEditions.length === 0 ? (
              <div className="rounded-md border border-dashed p-6 text-center text-sm text-muted-foreground">
                {group.emptyText}
              </div>
            ) : (
              <div className="space-y-2">
                {groupEditions.map((edition) => (
                  <div
                    key={edition.publication_id}
                    className="flex items-start justify-between gap-3 rounded-md border px-4 py-3 text-sm"
                  >
                    <div className="flex-1 space-y-2">
                      <span>{edition.reference}</span>
                      {edition.kind === 'electronic' ? (
                        <div className="flex items-center gap-2">
                          <Label
                            htmlFor={`edition-access-date-${group.category}-${edition.publication_id}`}
                            className="text-xs text-muted-foreground"
                          >
                            Дата обращения
                          </Label>
                          <Input
                            id={`edition-access-date-${group.category}-${edition.publication_id}`}
                            type="date"
                            value={edition.access_date ?? ''}
                            onChange={(event) =>
                              setAccessDate(
                                edition.publication_id,
                                group.category,
                                event.target.value,
                              )
                            }
                            className="w-40"
                          />
                          {edition.access_date ? null : (
                            <span className="text-xs text-destructive">Укажите дату обращения</span>
                          )}
                        </div>
                      ) : null}
                    </div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      aria-label={`Открепить источник «${edition.title}»`}
                      title="Открепить источник"
                      onClick={() => detach(edition.publication_id, group.category)}
                    >
                      <X className="h-4 w-4 text-muted-foreground" />
                    </Button>
                  </div>
                ))}
              </div>
            )}
            <div className="flex items-center justify-between rounded-md border bg-muted/50 px-4 py-3 text-sm">
              <span>Выбрано источников: {groupEditions.length}</span>
              <AttachPublicationDialog
                selectedIds={groupRows.map((row) => row.publication_id)}
                onToggle={(publicationId, isAttached) =>
                  isAttached
                    ? detach(publicationId, group.category)
                    : attach(publicationId, group.category)
                }
                onCreated={(publication) => attachCreated(publication, group.category)}
              />
            </div>
          </section>
        )
      })}
    </div>
  )
}
