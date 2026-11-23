import { Link } from 'react-router-dom'
import { Button } from '@/shared/ui/button'

export default function NotFoundPage(): JSX.Element {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 p-4 text-center">
      <h1 className="text-4xl font-bold">404</h1>
      <p className="text-muted-foreground">Страница не найдена</p>
      <Button asChild>
        <Link to="/users">На главную</Link>
      </Button>
    </div>
  )
}
