import { Search, Users } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { can } from '@/entities/user/lib/permissions'
import { useRolesQuery } from '@/entities/role/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { useUsersQuery } from '@/entities/user/hooks'
import { CreateUserDialog } from '@/features/users/create-user-dialog'
import { UsersTable } from '@/features/users/users-table'
import { Button } from '@/shared/ui/button'
import { Combobox } from '@/shared/ui/combobox'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Input } from '@/shared/ui/input'
import { useDebouncedValue } from '@/shared/lib/useDebouncedValue'
import { useLocalStorageState } from '@/shared/lib/useLocalStorageState'
import { Spinner } from '@/shared/ui/spinner'

const PAGE_SIZE = 20

export default function UsersPage(): JSX.Element {
  const [searchParams, setSearchParams] = useSearchParams()
  const meQuery = useMeQuery()

  const search = searchParams.get('search') ?? ''
  const roleIdParam = searchParams.get('role_id') ?? ''
  const page = Math.max(1, Number(searchParams.get('page') ?? '1') || 1)
  const debouncedSearch = useDebouncedValue(search)
  const rolesQuery = useRolesQuery()

  // Фильтр по роли: приоритет у URL, иначе — сохранённый выбор пользователя
  const [savedRoleId, setSavedRoleId] = useLocalStorageState<string | null>(
    'ui.users.role-filter',
    null,
    {
      validate: (value): value is string | null => value === null || typeof value === 'string',
    },
  )
  const roles = rolesQuery.data ?? []
  const roleId =
    roleIdParam || (savedRoleId !== null && roles.some((role) => role.id === savedRoleId))
      ? roleIdParam || savedRoleId
      : ''

  const usersQuery = useUsersQuery({
    search: debouncedSearch || undefined,
    role_id: roleId || undefined,
    skip: (page - 1) * PAGE_SIZE,
    limit: PAGE_SIZE,
  })

  const setParam = (key: string, value: string): void => {
    const next = new URLSearchParams(searchParams)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setSearchParams(next, { replace: true })
  }

  const user = meQuery.data
  const total = usersQuery.data?.total ?? 0
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Пользователи</h1>
        <p className="mt-1 text-muted-foreground">
          Создание, редактирование и управление доступом пользователей
        </p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <CardTitle className="flex items-center gap-2 text-xl">
                <Users className="h-5 w-5" />
                Список пользователей
              </CardTitle>
              <CardDescription>Всего: {total}</CardDescription>
            </div>
            {can(user, 'users:create') ? <CreateUserDialog /> : null}
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                className="pl-9"
                placeholder="Поиск по логину, email или ФИО"
                value={search}
                onChange={(event) => setParam('search', event.target.value)}
              />
            </div>
            <div className="sm:w-56">
              <Combobox
                value={roleId || null}
                onChangeValue={(value) => {
                  setParam('role_id', value)
                  setSavedRoleId(value || null)
                }}
                options={roles.map((role) => ({
                  value: role.id,
                  label: role.name,
                  hint: role.code,
                }))}
                noneLabel="Все роли"
                placeholder="Все роли"
              />
            </div>
          </div>

          {usersQuery.isPending ? <Spinner label="Загружаем пользователей..." /> : null}

          {usersQuery.isError ? (
            <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
              Не удалось загрузить пользователей
            </div>
          ) : null}

          {usersQuery.data && usersQuery.data.items.length === 0 ? (
            <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
              Пользователи не найдены
            </div>
          ) : null}

          {usersQuery.data && usersQuery.data.items.length > 0 ? (
            <UsersTable
              users={usersQuery.data.items}
              canEdit={can(user, 'users:update')}
              canDelete={can(user, 'users:delete')}
            />
          ) : null}

          {totalPages > 1 ? (
            <div className="flex items-center justify-end gap-3">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setParam('page', String(page - 1))}
              >
                Назад
              </Button>
              <span className="text-sm text-muted-foreground">
                Страница {page} из {totalPages}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => setParam('page', String(page + 1))}
              >
                Вперёд
              </Button>
            </div>
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
