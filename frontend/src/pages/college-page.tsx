import { School } from 'lucide-react'
import { useCollegeProfileQuery } from '@/entities/college/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CollegeProfileForm } from '@/features/college/college-profile-form'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'

/** Реквизиты образовательной организации для документов и шаблонов. */
export default function CollegePage(): JSX.Element {
  const meQuery = useMeQuery()
  const profileQuery = useCollegeProfileQuery()
  const canManage = can(meQuery.data, 'directories:manage')

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Колледж</h1>
        <p className="mt-1 text-muted-foreground">
          Министерство, полное и краткое наименование образовательной организации.
        </p>
      </div>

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
              canManage={canManage}
            />
          ) : null}
        </CardContent>
      </Card>
    </div>
  )
}
