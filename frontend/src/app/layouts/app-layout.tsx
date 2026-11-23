import { Outlet } from 'react-router-dom'
import { useMeQuery } from '@/entities/session/hooks'
import { LogoutButton } from '@/features/auth/logout-button'
import { UserRoleBadge } from '@/entities/user/ui/user-role-badge'
import { Badge } from '@/shared/ui/badge'

export function AppLayout(): JSX.Element {
  const meQuery = useMeQuery()
  const user = meQuery.data

  return (
    <div className="min-h-screen bg-muted/30">
      <header className="border-b bg-background">
        <div className="container flex h-16 items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="text-base font-semibold">Work Program Creator</span>
            <Badge variant="outline">v0.1</Badge>
          </div>
          <div className="flex items-center gap-4">
            {user ? (
              <div className="hidden items-center gap-3 sm:flex">
                <div className="text-right">
                  <div className="text-sm font-medium leading-none">{user.login}</div>
                  <div className="mt-1 text-xs text-muted-foreground">{user.email}</div>
                </div>
                <UserRoleBadge role={user.role} />
              </div>
            ) : null}
            <LogoutButton />
          </div>
        </div>
      </header>
      <main className="container py-8">
        <Outlet />
      </main>
    </div>
  )
}
