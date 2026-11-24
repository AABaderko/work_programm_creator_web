import type { PropsWithChildren } from 'react'
import { Navigate } from 'react-router-dom'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { Spinner } from '@/shared/ui/spinner'

interface RequirePermissionProps extends PropsWithChildren {
  permission: string
}

/** Не пускает на маршрут без права; редиректит на главное меню. */
export function RequirePermission({
  permission,
  children,
}: RequirePermissionProps): JSX.Element {
  const meQuery = useMeQuery()

  if (meQuery.isPending) {
    return <Spinner label="Проверяем доступ..." />
  }

  if (!can(meQuery.data, permission)) {
    return <Navigate to="/home" replace />
  }

  return <>{children}</>
}
