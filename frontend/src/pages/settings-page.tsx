import { School, Sparkles } from 'lucide-react'
import { useCollegeProfileQuery } from '@/entities/college/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { AppearanceSettings } from '@/features/appearance/appearance-settings'
import { CollegeProfileForm } from '@/features/college/college-profile-form'
import { AiSettingsForm } from '@/features/aiSettings/ai-settings-form'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

/** Единая страница «Настройки»: вид сайта, реквизиты колледжа и настройки ИИ. */
export default function SettingsPage(): JSX.Element {
  const meQuery = useMeQuery()
  const canManageDirectories = can(meQuery.data, 'directories:manage')
  const canReadDirectories = can(meQuery.data, 'directories:read')
  const canManageAi = can(meQuery.data, 'ai:manage')
  const profileQuery = useCollegeProfileQuery(canReadDirectories)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Настройки</h1>
        <p className="mt-1 text-muted-foreground">
          Внешний вид сайта, реквизиты организации и подключение к ИИ.
        </p>
      </div>

      {canManageDirectories ? (
        <AppearanceSettings canManage={canManageDirectories} />
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Внешний вид сайта</CardTitle>
            <CardDescription>
              Доступно пользователям с правом управления справочниками.
            </CardDescription>
          </CardHeader>
        </Card>
      )}

      {canReadDirectories ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-xl">
              <School className="h-5 w-5" />
              Реквизиты организации
            </CardTitle>
            <CardDescription>
              Эти данные доступны в шаблонах рабочих программ как college.*
            </CardDescription>
          </CardHeader>
          <CardContent>
            {profileQuery.isPending ? <Spinner label="Загружаем реквизиты..." /> : null}
            {profileQuery.isError ? (
              <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
                Не удалось загрузить реквизиты колледжа
              </div>
            ) : null}
            {profileQuery.data ? (
              <CollegeProfileForm
                key={profileQuery.data.updated_at}
                profile={profileQuery.data}
                canManage={canManageDirectories}
              />
            ) : null}
          </CardContent>
        </Card>
      ) : null}

      {canManageAi ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-xl">
              <Sparkles className="h-5 w-5" />
              Настройки ИИ
            </CardTitle>
            <CardDescription>
              Подключение к OpenAI-совместимому API: ссылка, ключ и модель для обработки примерных
              рабочих программ.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <AiSettingsForm />
          </CardContent>
        </Card>
      ) : null}
    </div>
  )
}
