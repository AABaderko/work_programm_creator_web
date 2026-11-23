import { useNavigate } from 'react-router-dom'
import { LogOut } from 'lucide-react'
import { useLogoutMutation } from '@/entities/session/hooks'
import { Button } from '@/shared/ui/button'

export function LogoutButton(): JSX.Element {
  const navigate = useNavigate()
  const logout = useLogoutMutation()

  const handleLogout = (): void => {
    logout.mutate(undefined, {
      onSuccess: () => navigate('/login', { replace: true }),
    })
  }

  return (
    <Button variant="ghost" size="sm" onClick={handleLogout} disabled={logout.isPending}>
      <LogOut className="h-4 w-4" />
      Выйти
    </Button>
  )
}
