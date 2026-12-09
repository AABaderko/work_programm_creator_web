import { useState } from 'react'
import {
  BookCopy,
  BookOpen,
  Briefcase,
  Building2,
  ChevronLeft,
  ChevronRight,
  FileText,
  Hash,
  Home,
  Layers,
  Library,
  ListTree,
  School,
  Settings2,
  Sparkles,
  Users,
} from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { getRoleColorClasses } from '@/entities/user/lib/role-colors'
import { LogoutButton } from '@/features/auth/logout-button'
import { cn } from '@/shared/lib/utils'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'

interface NavItem {
  to: string
  label: string
  icon: typeof Users
  permission?: string
}

interface NavGroup {
  label: string
  items: NavItem[]
}

const navGroups: NavGroup[] = [
  {
    label: 'Главная',
    items: [
      { to: '/home', label: 'Главная страница', icon: Home },
      {
        to: '/college',
        label: 'Настройки колледжа',
        icon: School,
        permission: 'directories:read',
      },
      { to: '/users', label: 'Пользователи', icon: Users, permission: 'users:read' },
      { to: '/positions', label: 'Должности', icon: Briefcase, permission: 'directories:read' },
      { to: '/departments', label: 'Отделения', icon: Building2, permission: 'directories:read' },
      { to: '/cmks', label: 'ЦМК', icon: Layers, permission: 'directories:read' },
      {
        to: '/settings',
        label: 'Настройки ИИ',
        icon: Sparkles,
        permission: 'ai:manage',
      },
    ],
  },
  {
    label: 'Учебные планы',
    items: [
      {
        to: '/educational-plans',
        label: 'Учебные планы',
        icon: BookOpen,
        permission: 'plans:read',
      },
      {
        to: '/base-sections',
        label: 'Базовые разделы',
        icon: ListTree,
        permission: 'base_sections:manage',
      },
      {
        to: '/specialty-departments',
        label: 'Коды отделений',
        icon: Hash,
        permission: 'directories:read',
      },
    ],
  },
  {
    label: 'Рабочая программа',
    items: [
      {
        to: '/work-programs',
        label: 'Рабочие программы',
        icon: FileText,
        permission: 'plans:read',
      },
      {
        to: '/work-programs/settings',
        label: 'Виды и подсчет часов',
        icon: Settings2,
        permission: 'plans:manage',
      },
      {
        to: '/publications',
        label: 'Печатные и электронные издания',
        icon: Library,
        permission: 'plans:read',
      },
      {
        to: '/sample-programs',
        label: 'Примерные рабочие программы',
        icon: BookCopy,
        permission: 'plans:read',
      },
    ],
  },
]

export function AppLayout(): JSX.Element {
  const meQuery = useMeQuery()
  const user = meQuery.data
  const visibleGroups = navGroups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.permission || can(user, item.permission)),
    }))
    .filter((group) => group.items.length > 0)
  const [sidebarOpen, setSidebarOpen] = useState(true)

  return (
    <div className="min-h-screen bg-muted/30">
      <header className="sticky top-0 z-40 border-b bg-background">
        <div className="container flex h-16 items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="text-base font-semibold">Work Program Creator</span>
            <Badge variant="outline">v0.1</Badge>
          </div>
          <div className="flex items-center gap-4">
            {user ? (
              <div
                className={cn(
                  'hidden rounded-md border px-3 py-1.5 text-right sm:block',
                  getRoleColorClasses(user.role.code),
                )}
              >
                <div className="text-sm font-medium leading-none">{user.full_name}</div>
                {user.position?.name ? (
                  <div className="mt-1 text-xs opacity-80">{user.position.name}</div>
                ) : null}
              </div>
            ) : null}
            <LogoutButton />
          </div>
        </div>
      </header>

      <div className="flex min-h-[calc(100vh-4rem)] flex-col lg:flex-row">
        {visibleGroups.length > 0 ? (
          <>
            <aside
              className={cn(
                'hidden shrink-0 border-r bg-card transition-[width] duration-200 lg:sticky lg:top-16 lg:flex lg:h-[calc(100vh-4rem)] lg:flex-col',
                sidebarOpen ? 'lg:w-64' : 'lg:w-16',
              )}
            >
              <div className="flex h-full flex-col p-2">
                <div
                  className={cn(
                    'mb-2 flex items-center',
                    sidebarOpen ? 'justify-between px-2' : 'justify-center',
                  )}
                >
                  {sidebarOpen ? (
                    <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Навигация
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

                <nav className="flex flex-col gap-1" aria-label="Навигация">
                  {visibleGroups.map((group) => (
                    <div key={group.label} className="space-y-1">
                      {sidebarOpen ? (
                        <p className="px-3 pb-1 pt-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                          {group.label}
                        </p>
                      ) : (
                        <div className="mx-2 border-t" />
                      )}
                      {group.items.map((item) => {
                        const Icon = item.icon
                        return (
                          <NavLink
                            key={item.to}
                            to={item.to}
                            end={item.to === '/work-programs'}
                            title={item.label}
                            aria-label={item.label}
                            className={({ isActive }) =>
                              cn(
                                'flex items-center rounded-md py-2 text-sm font-medium transition-colors',
                                sidebarOpen ? 'gap-3 px-3' : 'justify-center px-0',
                                isActive
                                  ? 'bg-primary text-primary-foreground'
                                  : 'text-foreground hover:bg-accent hover:text-accent-foreground',
                              )
                            }
                          >
                            <Icon className="h-4 w-4 shrink-0" />
                            {sidebarOpen ? <span>{item.label}</span> : null}
                          </NavLink>
                        )
                      })}
                    </div>
                  ))}
                </nav>
              </div>
            </aside>

            <div className="border-b bg-card p-2 lg:hidden">
              {visibleGroups.map((group) => (
                <div key={group.label} className="mb-1 last:mb-0">
                  <p className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
                    {group.label}
                  </p>
                  <nav className="flex flex-row gap-1" aria-label={group.label}>
                    {group.items.map((item) => {
                      const Icon = item.icon
                      return (
                        <NavLink
                          key={item.to}
                          to={item.to}
                          end={item.to === '/work-programs'}
                          title={item.label}
                          aria-label={item.label}
                          className={({ isActive }) =>
                            cn(
                              'flex flex-1 items-center justify-center rounded-md px-0 py-2 text-sm font-medium transition-colors',
                              isActive
                                ? 'bg-primary text-primary-foreground'
                                : 'text-foreground hover:bg-accent hover:text-accent-foreground',
                            )
                          }
                        >
                          <Icon className="h-4 w-4 shrink-0" />
                        </NavLink>
                      )
                    })}
                  </nav>
                </div>
              ))}
            </div>
          </>
        ) : null}

        <main className="min-w-0 flex-1">
          <div className="container py-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
