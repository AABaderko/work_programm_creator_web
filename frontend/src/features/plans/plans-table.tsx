import { ExternalLink } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useDeleteEducationalPlanMutation } from '@/entities/educationalPlan/hooks'
import { programKindLabel } from '@/entities/educationalPlan/lib/program-kind'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { DownloadPlanFileButton } from '@/features/plans/download-plan-file-button'
import { EditPlanDialog } from '@/features/plans/edit-plan-dialog'
import { formatDate } from '@/shared/lib/date'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'

interface PlansTableProps {
  plans: EducationalPlan[]
  canManage: boolean
}

export function PlansTable({ plans, canManage }: PlansTableProps): JSX.Element {
  const deleteMutation = useDeleteEducationalPlanMutation()

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Группа</TableHead>
          <TableHead>Наименование</TableHead>
          <TableHead>Шифр</TableHead>
          <TableHead>Год</TableHead>
          <TableHead>ФГОС</TableHead>
          <TableHead>Форма обучения</TableHead>
          <TableHead>Загружен</TableHead>
          <TableHead className="text-right">Действия</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {plans.map((plan) => (
          <TableRow key={plan.id}>
            <TableCell className="font-medium">{plan.group_name ?? '—'}</TableCell>
            <TableCell>
              <div className="flex flex-col gap-1">
                <span>{plan.spec_name}</span>
                <Badge variant="outline" className="w-fit">
                  {programKindLabel(plan.program_kind)}
                </Badge>
              </div>
            </TableCell>
            <TableCell>{plan.spec_code}</TableCell>
            <TableCell>{plan.year_begin}</TableCell>
            <TableCell>
              <Badge variant="secondary">{plan.fgos_version}</Badge>
            </TableCell>
            <TableCell>{plan.ed_form}</TableCell>
            <TableCell>{formatDate(plan.uploaded_at)}</TableCell>
            <TableCell>
              <div className="flex justify-end gap-1">
                {plan.file_id ? (
                  <DownloadPlanFileButton planId={plan.id} fileName={plan.file_name} />
                ) : null}
                <Button
                  asChild
                  variant="ghost"
                  size="icon"
                  title="Открыть план"
                  aria-label={`Открыть ${plan.spec_code}`}
                >
                  <Link to={`/educational-plans/${plan.id}`}>
                    <ExternalLink className="h-4 w-4" />
                  </Link>
                </Button>
                {canManage ? (
                  <>
                    <EditPlanDialog plan={plan} />
                    <DeleteDirectoryDialog
                      entityLabel="учебный план"
                      name={plan.spec_name}
                      successMessage="Учебный план удалён"
                      errorMessage="Не удалось удалить учебный план"
                      isPending={deleteMutation.isPending}
                      ariaLabel={`Удалить ${plan.spec_code}`}
                      onConfirm={() => deleteMutation.mutateAsync(plan.id)}
                    />
                  </>
                ) : null}
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
