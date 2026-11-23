import { Navigate } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'
import { useMeQuery } from '@/entities/session/hooks'
import { LoginForm } from '@/features/auth/login-form'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'

export default function LoginPage(): JSX.Element {
  const meQuery = useMeQuery()

  if (meQuery.data) {
    return <Navigate to="/users" replace />
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-muted/30 p-4">
      <Card className="w-full max-w-md shadow-lg">
        <CardHeader className="space-y-3 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-primary text-primary-foreground">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <CardTitle className="text-2xl">Вход в систему</CardTitle>
          <CardDescription>Work Program Creator — управление пользователями</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <LoginForm />
          <p className="rounded-md bg-muted p-3 text-center text-xs text-muted-foreground">
            Демо-доступ: логин <strong>admin</strong>, пароль <strong>admin12345</strong>
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
