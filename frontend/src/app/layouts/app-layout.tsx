import { useState } from 'react'
import { Briefcase, Building2, ChevronLeft, ChevronRight, Layers, Users } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { LogoutButton } from '@/features/auth/logout-button'
import { UserRoleBadge } from '@/entities/user/ui/user-role-badge'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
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
  const [sidebarOpen, setSidebarOpen] = useState(true)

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
          {visibleItems.length > 0 ? (
            <aside
              className={cn(
                'w-full shrink-0 lg:sticky lg:top-8 lg:transition-[width] lg:duration-200',
                sidebarOpen ? 'lg:w-64' : 'lg:w-16',
              )}
            >
              <div className="rounded-lg border bg-card p-2 shadow-sm">
                <div
                  className={cn(
                    'mb-2 hidden items-center lg:flex',
                    sidebarOpen ? 'justify-between px-2' : 'justify-center',
                  )}
                >
                  {sidebarOpen ? (
                    <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Справочники
                    </span>
                  ) : null}
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 shrink-0"
                    aria-label={sidebarOpen ? 'Свернуть меню' : 'Развернуть меню'}
                    title={sidebarOpen ? 'Свернуть меню' : 'Развернуть меню'}
                    onClick={() => setSidebarOpen((open) => !open)}
                  >
                    {sidebarOpen ? (
                      <ChevronLeft className="h-4 w-4" />
                    ) : (
                      <ChevronRight className="h-4 w-4" />
                    )}
                  </Button>
                </div>

                <nav className="flex flex-row gap-1 lg:flex-col" aria-label="Управление справочниками">
                  {visibleItems.map((item) => {
                    const Icon = item.icon
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        title={item.label}
                        aria-label={item.label}
                        className={({ isActive }) =>
                          cn(
                            'flex flex-1 items-center justify-center rounded-md px-0 py-2 text-sm font-medium transition-colors lg:flex-none lg:justify-start',
                            sidebarOpen ? 'lg:gap-3 lg:px-3' : 'lg:justify-center lg:px-0',
                            isActive
                              ? 'bg-primary text-primary-foreground'
                              : 'text-foreground hover:bg-accent hover:text-accent-foreground',
                          )
                        }
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        <span className={cn('hidden', sidebarOpen && 'lg:inline')}>
                          {item.label}
                        </span>
                      </NavLink>
                    )
                  })}
                </nav>
              </div>
            </aside>
          ) : null}

          <main className="min-w-0 flex-1">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  )
}
