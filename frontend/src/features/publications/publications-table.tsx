import { useState, type MouseEvent } from 'react'
import { toast } from 'sonner'
import { Copy } from 'lucide-react'
import { useDeletePublicationMutation } from '@/entities/publication/hooks'
import { PUBLICATION_KIND_LABELS } from '@/entities/publication/types'
import type { Publication } from '@/entities/publication/types'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { EditPublicationDialog } from './publication-dialogs'

interface PublicationsTableProps {
  publications: Publication[]
  /** Может изменять/удалять: админ/менеджер или автор записи. */
  canEdit: (publication: Publication) => boolean
}

function copyReference(event: MouseEvent<HTMLButtonElement>, reference: string): void {
  event.preventDefault()
  void navigator.clipboard
    .writeText(reference)
    .then(() => toast.success('Ссылка скопирована'))
    .catch(() => toast.error('Не удалось скопировать ссылку'))
}

/** Таблица справочника изданий с готовыми ссылками по ГОСТ. */
export function PublicationsTable({
  publications,
  canEdit,
}: PublicationsTableProps): JSX.Element {
  const deleteMutation = useDeletePublicationMutation()
  const [deletedId, setDeletedId] = useState<string | null>(null)

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="w-12">№</TableHead>
          <TableHead>Библиографическое описание</TableHead>
          <TableHead className="w-44">Тип</TableHead>
          <TableHead className="w-36 text-right">Действия</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {publications.map((publication, index) => (
          <TableRow key={publication.id}>
            <TableCell className="font-medium">{index + 1}</TableCell>
            <TableCell className="whitespace-pre-line">{publication.reference}</TableCell>
            <TableCell>
              <Badge variant="outline">{PUBLICATION_KIND_LABELS[publication.kind]}</Badge>
            </TableCell>
            <TableCell>
              <div className="flex justify-end gap-1">
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Скопировать ссылку «${publication.title}»`}
                  title="Скопировать ссылку"
                  onClick={(event) => copyReference(event, publication.reference)}
                >
                  <Copy className="h-4 w-4" />
                </Button>
                {canEdit(publication) ? (
                  <>
                    <EditPublicationDialog publication={publication} />
                    <DeleteDirectoryDialog
                      entityLabel="источник"
                      name={publication.title}
                      successMessage="Источник удалён"
                      errorMessage="Не удалось удалить источник"
                      isPending={deleteMutation.isPending && deletedId === publication.id}
                      ariaLabel={`Удалить источник «${publication.title}»`}
                      onConfirm={async () => {
                        setDeletedId(publication.id)
                        await deleteMutation.mutateAsync(publication.id)
                        setDeletedId(null)
                      }}
                    />
                  </>
                ) : null}
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
