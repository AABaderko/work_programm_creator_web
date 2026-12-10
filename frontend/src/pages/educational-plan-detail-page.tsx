import { Link, useParams } from 'react-router-dom'
import { useEducationalPlanQuery } from '@/entities/educationalPlan/hooks'
import { useMeQuery } from '@/entities/session/hooks'
import { can } from '@/entities/user/lib/permissions'
import { AuditoriumsSection } from '@/features/plans/auditoriums-section'
import { CompetenciesSection } from '@/features/plans/competencies-section'
import { DisciplineCompetenciesSection } from '@/features/plans/discipline-competencies-section'
import { DisciplineControlsSection } from '@/features/plans/discipline-controls-section'
import { DiffCreditsSwitch } from '@/features/plans/diff-credits-switch'
import { DisciplineSemestersSection } from '@/features/plans/discipline-semesters-section'
import { DisciplinesSection } from '@/features/plans/disciplines-section'
import { DownloadPlanFileButton } from '@/features/plans/download-plan-file-button'
import { EditPlanDialog } from '@/features/plans/edit-plan-dialog'
import { PlanSectionsSection } from '@/features/plans/plan-sections-section'
import { PlanSummary } from '@/features/plans/plan-summary'
import { PracticeCompetenciesSection } from '@/features/plans/practice-competencies-section'
import { PracticeSemestersSection } from '@/features/plans/practice-semesters-section'
import { PracticesSection } from '@/features/plans/practices-section'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'
import { Tabs, type TabItem } from '@/shared/ui/tabs'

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
      group: 'common',
      content: <PlanSectionsSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'competencies',
      label: 'Компетенции',
      group: 'common',
      content: <CompetenciesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'auditoriums',
      label: 'Аудитории',
      group: 'common',
      content: <AuditoriumsSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'disciplines',
      label: 'Дисциплины',
      group: 'disciplines',
      content: <DisciplinesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'discipline-semesters',
      label: 'Семестры дисциплин',
      group: 'disciplines',
      content: <DisciplineSemestersSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'discipline-controls',
      label: 'Промежуточная аттестация',
      group: 'disciplines',
      content: <DisciplineControlsSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'discipline-competencies',
      label: 'Компетенции дисциплин',
      group: 'disciplines',
      content: <DisciplineCompetenciesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'practices',
      label: 'Практики',
      group: 'practices',
      content: <PracticesSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'practice-semesters',
      label: 'Семестры практик',
      group: 'practices',
      content: <PracticeSemestersSection planId={plan.id} canManage={canManage} />,
    },
    {
      id: 'practice-competencies',
      label: 'Компетенции практик',
      group: 'practices',
      content: <PracticeCompetenciesSection planId={plan.id} canManage={canManage} />,
    },
  ]

  return (
    <div className="space-y-6">
      <PlanSummary
        plan={plan}
        actions={
          <>
            {canManage ? <DiffCreditsSwitch plan={plan} /> : null}
            {plan.file_id ? (
              <DownloadPlanFileButton planId={plan.id} fileName={plan.file_name} />
            ) : null}
            {canManage ? <EditPlanDialog plan={plan} /> : null}
          </>
        }
      />

      <Tabs tabs={tabs} />
    </div>
  )
}
