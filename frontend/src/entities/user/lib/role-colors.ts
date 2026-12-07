/** Цветовые классы для ролей. Контейнер с ФИО/должностью окрашивается по роли. */
const ROLE_COLOR_CLASSES: Record<string, string> = {
  admin:
    'border-red-200 bg-red-50 text-red-900 dark:border-red-800 dark:bg-red-950 dark:text-red-100',
  manager:
    'border-amber-200 bg-amber-50 text-amber-900 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-100',
  user: 'border-sky-200 bg-sky-50 text-sky-900 dark:border-sky-800 dark:bg-sky-950 dark:text-sky-100',
}

const DEFAULT_ROLE_COLOR_CLASS =
  'border-slate-200 bg-slate-50 text-slate-900 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-100'

export function getRoleColorClasses(roleCode: string): string {
  return ROLE_COLOR_CLASSES[roleCode] ?? DEFAULT_ROLE_COLOR_CLASS
}
