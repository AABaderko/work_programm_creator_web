import { useMemo, useState } from 'react'
import { toast } from 'sonner'
import { Check } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useCreatePublicationMutation, usePublicationsQuery } from '@/entities/publication/hooks'
import type { Publication } from '@/entities/publication/types'
import { Button } from '@/shared/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/shared/ui/dialog'
import { Input } from '@/shared/ui/input'
import { EMPTY_PUBLICATION_VALUES, PublicationForm } from './publication-form'

interface AttachPublicationDialogProps {
  selectedIds: string[]
  /** Клик по источнику в окне: прикрепляет или открепляет его у программы. */
  onToggle: (publicationId: string, attached: boolean) => void
  onCreated: (publication: Publication) => void
}

type DialogView = 'list' | 'create'

/**
 * Окно добавления источника на этапе 7: список справочника с поиском
 * и создание нового источника прямо из окна.
 */
export function AttachPublicationDialog({
  selectedIds,
  onToggle,
  onCreated,
}: AttachPublicationDialogProps): JSX.Element {
  const [open, setOpen] = useState(false)
  const [view, setView] = useState<DialogView>('list')
  const [search, setSearch] = useState('')
  const publicationsQuery = usePublicationsQuery({ limit: 500 })
  const createMutation = useCreatePublicationMutation()

  const publications = useMemo(() => {
    const items: Publication[] = publicationsQuery.data?.items ?? []
    const query = search.trim().toLowerCase()
    if (!query) return items
    return items.filter(
      (publication) =>
        publication.reference.toLowerCase().includes(query) ||
        publication.title.toLowerCase().includes(query),
    )
  }, [publicationsQuery.data, search])

  const handleOpenChange = (nextOpen: boolean): void => {
    setOpen(nextOpen)
    if (!nextOpen) {
      setView('list')
      setSearch('')
    }
  }

  const handleCreate = async (values: Parameters<typeof createMutation.mutateAsync>[0]) => {
    try {
      const publication = await createMutation.mutateAsync(values)
      toast.success('Источник добавлен в справочник')
      onCreated(publication)
      setView('list')
      setSearch('')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось добавить источник'))
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <Button variant="secondary" onClick={() => setOpen(true)}>
        Добавить источник
      </Button>
      <DialogContent className="sm:max-w-2xl">
        {view === 'list' ? (
          <>
            <DialogHeader>
              <DialogTitle>Добавить источник</DialogTitle>
              <DialogDescription>
                Найдите источник по описанию и нажмите на него: клик прикрепляет источник к
                программе, повторный клик по прикреплённому — открепляет.
              </DialogDescription>
            </DialogHeader>
            <Input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Поиск по описанию"
              aria-label="Поиск по описанию источника"
            />
            <div className="max-h-72 space-y-1 overflow-y-auto">
              {publicationsQuery.isPending ? (
                <p className="p-4 text-center text-sm text-muted-foreground">
                  Загрузка справочника...
                </p>
              ) : null}
              {publicationsQuery.isError ? (
                <p className="p-4 text-center text-sm text-destructive">
                  Не удалось загрузить справочник изданий
                </p>
              ) : null}
              {publicationsQuery.data && publications.length === 0 ? (
                <p className="p-4 text-center text-sm text-muted-foreground">
                  {search.trim() ? 'Ничего не найдено.' : 'Справочник пуст.'}
                </p>
              ) : null}
              {publications.map((publication) => {
                const isSelected = selectedIds.includes(publication.id)
                return (
                  <button
                    key={publication.id}
                    type="button"
                    onClick={() => onToggle(publication.id, isSelected)}
                    title={isSelected ? 'Открепить источник' : 'Прикрепить источник'}
                    className={`flex w-full items-start gap-3 rounded-md border px-4 py-3 text-left text-sm transition-colors ${
                      isSelected ? 'bg-muted/60 hover:bg-accent' : 'hover:bg-accent'
                    }`}
                  >
                    <Check
                      className={`mt-1 h-4 w-4 shrink-0 ${isSelected ? 'text-primary' : 'invisible'}`}
                    />
                    <span>{publication.reference}</span>
                  </button>
                )
              })}
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setView('create')}>
                Создать источник
              </Button>
              <Button type="button" onClick={() => handleOpenChange(false)}>
                Готово
              </Button>
            </DialogFooter>
          </>
        ) : (
          <>
            <DialogHeader>
              <DialogTitle>Новый источник</DialogTitle>
              <DialogDescription>
                Заполните области описания по ГОСТ Р 7.0.100-2018 — готовая ссылка соберётся
                автоматически.
              </DialogDescription>
            </DialogHeader>
            <div className="max-h-[60vh] overflow-y-auto pr-1">
              <PublicationForm
                defaultValues={EMPTY_PUBLICATION_VALUES}
                isSubmitting={createMutation.isPending}
                submitLabel="Создать и прикрепить"
                onCancel={() => setView('list')}
                onSubmit={handleCreate}
              />
            </div>
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}
