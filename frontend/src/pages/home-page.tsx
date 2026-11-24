import { Card, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'

/** Главное меню приложения. Пока без разделов, доступно всем авторизованным. */
export default function HomePage(): JSX.Element {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Главное меню</h1>
        <p className="mt-1 text-muted-foreground">Добро пожаловать в Work Program Creator</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-xl">Разделы появятся здесь</CardTitle>
          <CardDescription>
            Главное меню пока пустое. Доступные вам разделы будут добавлены по мере развития
            приложения.
          </CardDescription>
        </CardHeader>
      </Card>
    </div>
  )
}
