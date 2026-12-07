import { useId, useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { PlanUploadForm } from '@/features/plans/plan-upload-form'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardHeader } from '@/shared/ui/card'

interface PlanUploadSectionProps {
  onUploaded?: (plan: EducationalPlan) => void
}

/** Блок загрузки учебных планов, свёрнутый по умолчанию. */
export function PlanUploadSection({ onUploaded }: PlanUploadSectionProps): JSX.Element {
  const [expanded, setExpanded] = useState(false)
  const contentId = useId()

  return (
    <Card>
      <CardHeader className="space-y-0 p-4">
        <Button
          type="button"
          variant="ghost"
          className="-ml-2 h-auto w-full justify-start whitespace-normal p-2 text-left"
          aria-expanded={expanded}
          aria-controls={contentId}
          onClick={() => setExpanded((current) => !current)}
        >
          {expanded ? (
            <ChevronDown className="h-5 w-5 shrink-0" />
          ) : (
            <ChevronRight className="h-5 w-5 shrink-0" />
          )}
          <span className="flex flex-col items-start gap-1 font-normal">
            <span className="text-xl font-semibold leading-none tracking-tight">
              Загрузить учебный план
            </span>
            <span className="text-sm text-muted-foreground">
              Перетащите файлы или выберите их кнопкой. Группа подставится из имени файла — при
              необходимости её можно изменить перед загрузкой
            </span>
          </span>
        </Button>
      </CardHeader>
      {expanded ? (
        <CardContent id={contentId} className="pt-0">
          <PlanUploadForm onUploaded={onUploaded} />
        </CardContent>
      ) : null}
    </Card>
  )
}
