import { useState } from 'react'
import {
  BookCopy,
  GraduationCap,
  BookOpen,
  Briefcase,
  Building2,
  ChevronLeft,
  ChevronRight,
  FileText,
  Hash,
  Home,
  Inbox,
  KeyRound,
  Layers,
  LayoutTemplate,
  Library,
  ListTree,
  LogOut,
  Settings2,
  Users,
} from 'lucide-react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAppearanceLogoQuery, useAppearanceQuery } from '@/entities/appearance/hooks'
import { useLogoObjectUrl } from '@/entities/appearance/lib/use-logo-object-url'
import { useLogoTone } from '@/entities/appearance/lib/use-logo-tone'
import { useDarkMode } from '@/entities/appearance/lib/use-dark-mode'
import { useLogoutMutation, useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { getRoleColorClasses } from '@/entities/user/lib/role-colors'
import { ChangePasswordDialog } from '@/features/auth/change-password-dialog'
import { FeedbackNavButton } from '@/features/feedback/feedback-nav-button'
import { FeedbackReplyNotifier } from '@/features/feedback/feedback-reply-notifier'
import { cn } from '@/shared/lib/utils'
import { Button } from '@/shared/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/shared/ui/dropdown-menu'
import { PageErrorBoundary } from '@/shared/ui/page-error-boundary'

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
      { to: '/users', label: 'Пользователи', icon: Users, permission: 'users:read' },
      { to: '/positions', label: 'Должности', icon: Briefcase, permission: 'directories:read' },
      { to: '/departments', label: 'Отделения', icon: Building2, permission: 'directories:read' },
      { to: '/cmks', label: 'ЦМК', icon: Layers, permission: 'directories:read' },
      { to: '/settings', label: 'Настройки', icon: Settings2 },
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
        icon: GraduationCap,
        permission: 'plans:read',
      },
      {
        to: '/work-programs/settings',
        label: 'Часы и графы КП',
        icon: Settings2,
        permission: 'plans:read',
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
  {
    label: 'КТП',
    items: [
      {
        to: '/calendar-plans',
        label: 'Календарно-тематические планы',
        icon: FileText,
        permission: 'plans:read',
      },
      {
        to: '/calendar-plans/settings',
        label: 'Настройки КТП',
        icon: Settings2,
        permission: 'plans:manage',
      },
    ],
  },
  {
    label: 'Шаблоны',
    items: [
      {
        to: '/templates',
        label: 'Шаблоны',
        icon: LayoutTemplate,
        permission: 'plans:read',
      },
    ],
  },
  {
    label: 'Обратная связь',
    items: [
      {
        to: '/feedback',
        label: 'Обращения',
        icon: Inbox,
        permission: 'feedback:manage',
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
  const [passwordDialogOpen, setPasswordDialogOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const logout = useLogoutMutation()
  const appearanceQuery = useAppearanceQuery()
  const siteName = appearanceQuery.data?.site_name ?? ''
  const logoBackdrop = appearanceQuery.data?.logo_backdrop ?? true
  const hasLogo = Boolean(appearanceQuery.data?.logo_file_id)
  const logoQuery = useAppearanceLogoQuery(hasLogo)
  const logoUrl = useLogoObjectUrl(hasLogo ? logoQuery.data : undefined)
  const dark = useDarkMode()
  const logoTone = useLogoTone(logoUrl ?? undefined)
  // Логотип инвертируется, когда его тон плохо виден на фоне текущей темы:
  // тёмный логотип — в тёмной теме, светлый — в светлой.
  const invertLogo = (logoTone === 'dark' && dark) || (logoTone === 'light' && !dark)

  const handleLogout = (): void => {
    logout.mutate(undefined, {
      onSuccess: () => navigate('/login', { replace: true }),
    })
  }

  return (
    <div className="min-h-screen bg-muted/30">
      <header className="sticky top-0 z-40 border-b bg-background">
        <div className="flex h-16 w-full items-center justify-between gap-4 px-4 md:px-8">
          <div className="flex items-center gap-3">
            <div
              className={cn(
                'flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden',
                logoBackdrop ? 'rounded-md border bg-muted/30' : 'bg-transparent',
              )}
            >
              {logoUrl ? (
                <img
                  src={logoUrl}
                  alt="Логотип сайта"
                  className={cn('h-full w-full object-contain', invertLogo && 'invert')}
                />
              ) : null}
            </div>
            <span className="text-base font-semibold">{siteName}</span>
          </div>
          <div className="flex items-center gap-4">
            {user ? (
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <button
                    type="button"
                    className={cn(
                      'block rounded-md border px-3 py-1.5 text-right',
                      getRoleColorClasses(user.role.code),
                    )}
                    aria-label="Меню профиля"
                  >
                    <div className="text-sm font-medium leading-none">{user.short_name}</div>
                    {user.position?.name ? (
                      <div className="mt-1 text-xs opacity-80">{user.position.name}</div>
                    ) : null}
                  </button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem onSelect={() => setPasswordDialogOpen(true)}>
                    <KeyRound className="h-4 w-4" />
                    Сменить пароль
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem
                    className="text-destructive focus:text-destructive"
                    onSelect={handleLogout}
                  >
                    <LogOut className="h-4 w-4" />
                    Выйти
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            ) : null}
          </div>
        </div>
      </header>

      <ChangePasswordDialog open={passwordDialogOpen} onOpenChange={setPasswordDialogOpen} />
      <FeedbackReplyNotifier />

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

                <nav className="flex flex-1 flex-col gap-1 overflow-y-auto" aria-label="Навигация">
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
                <div className="mt-2 border-t pt-2">
                  <FeedbackNavButton collapsed={!sidebarOpen} />
                </div>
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
              <div className="mt-2 border-t pt-2 lg:hidden">
                <FeedbackNavButton />
              </div>
            </div>
          </>
        ) : null}

        <main className="min-w-0 flex-1">
          <div className="container py-8">
            <PageErrorBoundary resetKey={location.pathname}>
              <Outlet />
            </PageErrorBoundary>
          </div>
        </main>
      </div>
    </div>
  )
}
