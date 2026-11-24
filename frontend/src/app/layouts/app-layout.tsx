import { Briefcase, Building2, Layers, Users } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { LogoutButton } from '@/features/auth/logout-button'
import { UserRoleBadge } from '@/entities/user/ui/user-role-badge'
import { Badge } from '@/shared/ui/badge'
import { cn } from '@/shared/lib/utils'

interface NavItem {
  to: string
  label: string
  icon: typeof Users
  permission: string
}

const navItems: NavItem[] = [
  { to: '/users', label: 'Пользователи', icon: Users, permission: 'users:read' },
  { to: '/positions', label: 'Должности', icon: Briefcase, permission: 'directories:read' },
  { to: '/departments', label: 'Отделения', icon: Building2, permission: 'directories:read' },
  { to: '/cmks', label: 'ЦМК', icon: Layers, permission: 'directories:read' },
]

export function AppLayout(): JSX.Element {
  const meQuery = useMeQuery()
  const user = meQuery.data
  const visibleItems = navItems.filter((item) => can(user, item.permission))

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

      <div className="container py-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
          <main className="min-w-0 flex-1">
            <Outlet />
          </main>

          {visibleItems.length > 0 ? (
            <aside className="w-full shrink-0 lg:w-64">
              <div className="rounded-lg border bg-card p-4 shadow-sm">
                <div className="mb-3 px-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                  Справочники
                </div>
                <nav className="flex flex-col gap-1" aria-label="Управление справочниками">
                  {visibleItems.map((item) => {
                    const Icon = item.icon
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        className={({ isActive }) =>
                          cn(
                            'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                            isActive
                              ? 'bg-primary text-primary-foreground'
                              : 'text-foreground hover:bg-accent hover:text-accent-foreground',
                          )
                        }
                      >
                        <Icon className="h-4 w-4" />
                        {item.label}
                      </NavLink>
                    )
                  })}
                </nav>
              </div>
            </aside>
          ) : null}
        </div>
      </div>
    </div>
  )
}
