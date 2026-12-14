import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { TemplatesList } from '@/features/templates/templates-list'

export default function TemplatesPage(): JSX.Element {
  const meQuery = useMeQuery()
  const user = meQuery.data

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Шаблоны</h1>
        <p className="mt-1 text-muted-foreground">
          Предопределённые шаблоны документов. Шаблон можно скачать, изменить и загрузить свою
          версию. Новые виды и типы шаблонов добавляются только в backend.
        </p>
      </div>
      <TemplatesList canManage={can(user, 'plans:manage')} />
    </div>
  )
}
