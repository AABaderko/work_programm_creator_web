import { Card, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { useAppearanceQuery } from '@/entities/appearance/hooks'

/** Главное меню приложения. Пока без разделов, доступно всем авторизованным. */
export default function HomePage(): JSX.Element {
  const appearanceQuery = useAppearanceQuery()
  const siteName = appearanceQuery.data?.site_name

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Главное меню</h1>
        {siteName ? (
          <p className="mt-1 text-muted-foreground">Добро пожаловать в {siteName}</p>
        ) : null}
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
