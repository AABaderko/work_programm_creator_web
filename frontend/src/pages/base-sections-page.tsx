import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { BaseSectionsSection } from '@/features/plans/base-sections-section'

/** Справочник базовых разделов: структура разделов учебных планов. */
export default function BaseSectionsPage(): JSX.Element {
  const meQuery = useMeQuery()
  const canManage = can(meQuery.data, 'base_sections:manage')
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Базовые разделы</h1>
        <p className="mt-1 text-muted-foreground">
          Справочник структуры разделов учебных планов: наименование, код и группа
        </p>
      </div>
      <BaseSectionsSection canManage={canManage} />
    </div>
  )
}
