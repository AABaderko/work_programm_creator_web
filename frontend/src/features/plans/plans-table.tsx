import { ExternalLink } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useDeleteEducationalPlanMutation } from '@/entities/educationalPlan/hooks'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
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
          <TableHead>Специальность</TableHead>
          <TableHead>Шифр</TableHead>
          <TableHead>Год</TableHead>
          <TableHead>ФГОС</TableHead>
          <TableHead>Тип / форма</TableHead>
          <TableHead>Загружен</TableHead>
          <TableHead className="text-right">Действия</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {plans.map((plan) => (
          <TableRow key={plan.id}>
            <TableCell className="font-medium">
              <span className="flex items-center gap-2">
                {plan.group_name ?? '—'}
                {!plan.is_active ? <Badge variant="outline">Архив</Badge> : null}
              </span>
            </TableCell>
            <TableCell>{plan.spec_name}</TableCell>
            <TableCell>{plan.spec_code}</TableCell>
            <TableCell>{plan.year_begin}</TableCell>
            <TableCell>
              <Badge variant="secondary">{plan.fgos_version}</Badge>
            </TableCell>
            <TableCell>
              {plan.document_type} / {plan.ed_form}
            </TableCell>
            <TableCell>{formatDate(plan.uploaded_at)}</TableCell>
            <TableCell>
              <div className="flex justify-end gap-1">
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
