import { ArrowLeft } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { useEducationalPlanQuery } from '@/entities/educationalPlan/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { CompetenciesSection } from '@/features/plans/competencies-section'
import { DisciplineCompetenciesSection } from '@/features/plans/discipline-competencies-section'
import { DisciplineControlsSection } from '@/features/plans/discipline-controls-section'
import { DisciplineSemestersSection } from '@/features/plans/discipline-semesters-section'
import { DisciplinesSection } from '@/features/plans/disciplines-section'
import { EditPlanDialog } from '@/features/plans/edit-plan-dialog'
import { PlanSectionsSection } from '@/features/plans/plan-sections-section'
import { PracticeCompetenciesSection } from '@/features/plans/practice-competencies-section'
import { PracticeSemestersSection } from '@/features/plans/practice-semesters-section'
import { PracticesSection } from '@/features/plans/practices-section'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'
import { Tabs, type TabItem } from '@/shared/ui/tabs'

function formatDate(value: string | null): string {
  if (!value) return '—'
  return value.length > 10 ? value.slice(0, 16).replace('T', ' ') : value
}

interface MetadataRowProps {
  label: string
  value: string
}

function MetadataRow({ label, value }: MetadataRowProps): JSX.Element {
  return (
    <div className="space-y-1">
      <dt className="text-xs uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd className="text-sm font-medium">{value}</dd>
    </div>
  )
}

/** Карточка плана и все связанные с ним редактируемые таблицы. */
export default function EducationalPlanDetailPage(): JSX.Element {
  const { planId = '' } = useParams()
  const meQuery = useMeQuery()
  const planQuery = useEducationalPlanQuery(planId, Boolean(planId))
  const canManage = can(meQuery.data, 'plans:manage')

  if (planQuery.isPending) return <Spinner label="Загружаем учебный план..." />
  if (planQuery.isError || !planQuery.data) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-xl">Учебный план не найден</CardTitle>
          <CardDescription>План недоступен или был удалён.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild variant="outline">
            <Link to="/educational-plans">Вернуться к списку</Link>
          </Button>
        </CardContent>
      </Card>
    )
  }

  const plan = planQuery.data
  const tabs: TabItem[] = [
    {
      id: 'sections',
      label: 'Разделы учебного плана',
      content: <PlanSectionsSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'disciplines',
      label: 'Дисциплины',
      content: <DisciplinesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'discipline-semesters',
      label: 'Семестры дисциплин',
      content: <DisciplineSemestersSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'discipline-controls',
      label: 'Промежуточная аттестация',
      content: <DisciplineControlsSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'discipline-competencies',
      label: 'Компетенции дисциплин',
      content: <DisciplineCompetenciesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'competencies',
      label: 'Компетенции',
      content: <CompetenciesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'practices',
      label: 'Практики',
      content: <PracticesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'practice-semesters',
      label: 'Семестры практик',
      content: <PracticeSemestersSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'practice-competencies',
      label: 'Компетенции практик',
      content: <PracticeCompetenciesSection planId={plan.id} canManage={canManage} />,
    },
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Button asChild variant="ghost" size="sm" className="-ml-3">
            <Link to="/educational-plans">
              <ArrowLeft className="h-4 w-4" />К списку планов
            </Link>
          </Button>
          <h1 className="mt-2 text-3xl font-bold tracking-tight">{plan.spec_name}</h1>
          <p className="mt-1 text-muted-foreground">
            {plan.spec_code} · {plan.file_name}
          </p>
        </div>
        {canManage ? <EditPlanDialog plan={plan} /> : null}
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <CardTitle className="text-xl">Метаданные плана</CardTitle>
            <div className="flex gap-2">
              <Badge variant="secondary">ФГОС {plan.fgos_version}</Badge>
              <Badge variant="outline">{plan.document_type}</Badge>
              <Badge variant="outline">{plan.ed_form}</Badge>
            </div>
          </div>
          <CardDescription>Данные из файла {plan.file_name}</CardDescription>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
            <MetadataRow label="Группа" value={plan.group_name ?? '—'} />
            <MetadataRow label="Шифр" value={plan.spec_code} />
            <MetadataRow label="Год начала" value={String(plan.year_begin)} />
            <MetadataRow label="Номер ФГОС" value={plan.fgos_number ?? '—'} />
            <MetadataRow label="Дата ФГОС" value={formatDate(plan.fgos_date)} />
            <MetadataRow label="Протокол ЦМК" value={plan.ratif_number ?? '—'} />
            <MetadataRow label="Дата протокола" value={formatDate(plan.ratif_date)} />
            <MetadataRow label="Загружен" value={formatDate(plan.uploaded_at)} />
            <MetadataRow label="Изменён" value={formatDate(plan.changed_at)} />
          </dl>
        </CardContent>
      </Card>

      <Tabs tabs={tabs} />
    </div>
  )
}
