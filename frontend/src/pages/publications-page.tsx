import { useState } from 'react'
import { Library } from 'lucide-react'
import { useMeQuery } from '@/entities/session/hooks'
import { usePublicationsQuery } from '@/entities/publication/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CreatePublicationDialog } from '@/features/publications/publication-dialogs'
import { PublicationsTable } from '@/features/publications/publications-table'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Input } from '@/shared/ui/input'
import { Spinner } from '@/shared/ui/spinner'

export default function PublicationsPage(): JSX.Element {
  const meQuery = useMeQuery()
  const user = meQuery.data
  const publicationsQuery = usePublicationsQuery({ limit: 500 })
  const [search, setSearch] = useState('')

  const canEdit = (publication: { created_by_id: string | null }): boolean =>
    can(user, 'directories:manage') ||
    can(user, 'plans:manage') ||
    publication.created_by_id === user?.id

  const query = search.trim().toLowerCase()
  const publications = (publicationsQuery.data?.items ?? []).filter(
    (publication) =>
      query === '' ||
      publication.reference.toLowerCase().includes(query) ||
      publication.title.toLowerCase().includes(query),
  )

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Печатные и электронные издания</h1>
        <p className="mt-1 text-muted-foreground">
          Справочник источников по ГОСТ Р 7.0.100-2018. Готовую ссылку можно скопировать и
          переиспользовать в рабочих программах.
        </p>
      </div>
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Library className="h-5 w-5" />
                Источники
              </CardTitle>
              <CardDescription>Всего: {publications.length}</CardDescription>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Поиск по описанию"
                aria-label="Поиск по описанию"
                className="w-64"
              />
              <CreatePublicationDialog />
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {publicationsQuery.isPending ? <Spinner label="Загружаем источники..." /> : null}
          {publicationsQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить справочник изданий
            </div>
          ) : null}
          {publicationsQuery.data && publications.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              Источники не найдены
            </div>
          ) : null}
          {publicationsQuery.data && publications.length > 0 ? (
            <PublicationsTable publications={publications} canEdit={canEdit} />
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
