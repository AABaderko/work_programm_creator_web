import type { ReactNode } from 'react'
import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { programKindLabel } from '@/entities/educationalPlan/lib/program-kind'
import { formatDate, formatDateTime } from '@/shared/lib/date'
import { cn } from '@/shared/lib/utils'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'

type MetadataRowLayout = 'spread' | 'together' | 'compact'

interface MetadataRowProps {
  label: string
  value: string
  layout?: MetadataRowLayout
}

const rowLayoutClasses: Record<MetadataRowLayout, string> = {
  spread: 'space-y-1 sm:flex sm:items-baseline sm:justify-between sm:gap-3 sm:space-y-0',
  together: 'space-y-1 sm:flex sm:items-baseline sm:gap-3 sm:space-y-0',
  compact: 'sm:flex sm:items-baseline sm:gap-2',
}

function MetadataRow({ label, value, layout = 'spread' }: MetadataRowProps): JSX.Element {
  return (
    <div className={rowLayoutClasses[layout]}>
      <dt className="break-words text-[10px] uppercase tracking-wide text-muted-foreground sm:text-xs">
        {label}
      </dt>
      <dd className="text-sm font-medium sm:text-right">{value}</dd>
    </div>
  )
}

interface MetadataGroupProps {
  title: string
  children: ReactNode
  highlighted?: boolean
  className?: string
}

/** Группа полей с общим оформлением; фон выделяется только для ФГОС и «Утверждение». */
function MetadataGroup({
  title,
  children,
  highlighted = false,
  className,
}: MetadataGroupProps): JSX.Element {
  return (
    <div
      className={cn('min-w-0 rounded-lg border p-2 sm:p-4', highlighted && 'bg-muted', className)}
    >
      <h3 className="text-sm font-bold uppercase tracking-wide text-foreground">{title}</h3>
      <dl className="mt-3 space-y-3">{children}</dl>
    </div>
  )
}

interface PlanSummaryProps {
  plan: EducationalPlan
  actions?: ReactNode
}

/** Заголовок учебного плана и его метаданные, сгруппированные по смыслу. */
export function PlanSummary({ plan, actions }: PlanSummaryProps): JSX.Element {
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Button asChild variant="ghost" size="sm" className="-ml-3">
            <Link to="/educational-plans">
              <ArrowLeft className="h-4 w-4" />К списку планов
            </Link>
          </Button>
          <h1 className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1 text-3xl font-bold tracking-tight">
            <span className="text-lg font-semibold text-muted-foreground">{plan.spec_code}</span>
            <span>{plan.spec_name}</span>
          </h1>
        </div>
        {actions ? <div className="flex gap-2">{actions}</div> : null}
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <CardTitle className="text-xl">Метаданные плана</CardTitle>
            <div className="flex gap-2">
              <Badge variant="secondary">ФГОС {plan.fgos_version}</Badge>
              <Badge variant="outline">{programKindLabel(plan.program_kind)}</Badge>
              <Badge variant="outline">{plan.ed_form}</Badge>
            </div>
          </div>
          <CardDescription>Данные из файла {plan.file_name}</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-stretch">
            <MetadataGroup title="Учебный план" className="w-full sm:min-w-0 sm:flex-1">
              <MetadataRow layout="together" label="Группа" value={plan.group_name ?? '—'} />
              <MetadataRow layout="together" label="Год начала" value={String(plan.year_begin)} />
            </MetadataGroup>
            <div className="flex shrink-0 justify-end gap-2 sm:gap-4">
              <MetadataGroup title="ФГОС" highlighted className="flex-1 sm:flex-none">
                <MetadataRow label="Номер приказа" value={plan.fgos_number ?? '—'} />
                <MetadataRow label="Дата" value={formatDate(plan.fgos_date)} />
              </MetadataGroup>
              <MetadataGroup
                title="Утверждение"
                className="w-full sm:min-w-0 sm:flex-1"
                highlighted
              >
                <MetadataRow
                  layout="together"
                  label="План одобрен на заседании"
                  value={plan.ratif_name ?? '—'}
                />
                <MetadataRow
                  layout="together"
                  label="Номер протокола"
                  value={plan.ratif_number ?? '—'}
                />
                <MetadataRow
                  layout="together"
                  label="Дата протокола"
                  value={formatDate(plan.ratif_date)}
                />
              </MetadataGroup>
            </div>
          </div>
          <dl className="mt-4 flex flex-wrap gap-x-4 gap-y-2 border-t pt-4">
            <MetadataRow
              layout="compact"
              label="Дата создания"
              value={formatDateTime(plan.uploaded_at)}
            />
            <MetadataRow
              layout="compact"
              label="Дата изменения"
              value={formatDateTime(plan.changed_at)}
            />
          </dl>
        </CardContent>
      </Card>
    </>
  )
}
