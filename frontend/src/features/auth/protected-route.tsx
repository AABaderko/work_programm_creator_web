import type { PropsWithChildren } from 'react'
import { Navigate } from 'react-router-dom'
import { tokenStorage } from '@/api/token'
import { useMeQuery } from '@/entities/session/hooks'
import { Spinner } from '@/shared/ui/spinner'

export function ProtectedRoute({ children }: PropsWithChildren): JSX.Element {
  const meQuery = useMeQuery()

  if (tokenStorage.get() === null) {
    return <Navigate to="/login" replace />
  }
  if (meQuery.isPending) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner label="Проверяем сессию..." />
      </div>
    )
  }
  if (!meQuery.data) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}
