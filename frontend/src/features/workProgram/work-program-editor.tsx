import { useCallback, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, ArrowRight, CheckCircle2, Loader2, Lock } from 'lucide-react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import {
  useAdvanceWorkProgramMutation,
  useGenerateWorkProgramMutation,
} from '@/entities/workProgram/hooks'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardHeader } from '@/shared/ui/card'
import { useLocalStorageState } from '@/shared/lib/useLocalStorageState'
import { DownloadWorkProgramFileButton } from './download-work-program-file-button'
import { useWorkProgramAutosave } from './use-work-program-autosave'
import { StepAssessment } from './steps/step-assessment'
import { StepCompetencies } from './steps/step-competencies'
import { StepEditions } from './steps/step-editions'
import { StepHours } from './steps/step-hours'
import { StepMaterialSupport } from './steps/step-material-support'
import { StepSample } from './steps/step-sample'
import { StepThemes } from './steps/step-themes'
import { StepVerification } from './steps/step-verification'
import { STEPS } from './steps/types'

function sameErrors(left: string[] | undefined, right: string[]): boolean {
  if (!left || left.length !== right.length) return false
  return left.every((value, index) => value === right[index])
}

/** Пошаговый редактор рабочей программы с автосохранением. */
export function WorkProgramEditor({ detail }: { detail: WorkProgramDetail }): JSX.Element {
  // Последний этап пользователя для конкретной РП; протухший/невалидный откатывается к серверному
  const [storedStep, setStoredStep] = useLocalStorageState<number>(
    `ui.work-programs.${detail.id}.step`,
    Math.min(detail.current_step, STEPS.length),
    {
      validate: (value): value is number =>
        typeof value === 'number' && Number.isInteger(value) && value >= 1 && value <= STEPS.length,
    },
  )
  const activeStep = Math.min(storedStep, Math.max(detail.current_step, 1))
  const [errorsByStep, setErrorsByStep] = useState<Record<number, string[]>>({})
  const { save, flush } = useWorkProgramAutosave(detail.id)
  const advanceMutation = useAdvanceWorkProgramMutation(detail.id)
  const generateMutation = useGenerateWorkProgramMutation(detail.id)

  const reportErrors = useCallback(
    (errors: string[]): void => {
      setErrorsByStep((current) => {
        if (sameErrors(current[activeStep], errors)) return current
        return { ...current, [activeStep]: errors }
      })
    },
    [activeStep],
  )

  const currentErrors = errorsByStep[activeStep] ?? []
  const isCurrentStepPassed = activeStep < detail.current_step
  const isLastStep = activeStep === STEPS.length
  // Пока ИИ обрабатывает загруженный файл, продвигаться нельзя.
  const samplesProcessing = detail.samples_processing
  const canLeaveCurrentStep =
    (isCurrentStepPassed || currentErrors.length === 0) && !samplesProcessing
  // Незаполненные названия разделов/тем/занятий не доходят до сервера,
  // поэтому формирование блокируем по локальным ошибкам этапа 5.
  const thematicErrors = errorsByStep[5] ?? []
  const canGenerate =
    detail.current_step >= STEPS.length &&
    detail.generation_errors.length === 0 &&
    thematicErrors.length === 0

  const stepContent = useMemo(() => {
    const props = { detail, save, reportErrors }
    switch (activeStep) {
      case 1:
        return <StepVerification {...props} />
      case 2:
        return <StepSample {...props} />
      case 3:
        return <StepCompetencies {...props} />
      case 4:
        return <StepHours {...props} />
      case 5:
        return <StepThemes {...props} />
      case 6:
        return <StepMaterialSupport {...props} />
      case 7:
        return <StepEditions {...props} />
      case 8:
        return <StepAssessment {...props} />
      default:
        return null
    }
  }, [activeStep, detail, save, reportErrors])

  const handleNext = async (): Promise<void> => {
    if (!canLeaveCurrentStep || isLastStep) {
      if (currentErrors[0]) toast.error(currentErrors[0])
      return
    }
    try {
      await flush()
      if (isCurrentStepPassed) {
        setStoredStep((step) => Math.min(step + 1, STEPS.length))
        return
      }
      await advanceMutation.mutateAsync(activeStep)
      setStoredStep((step) => Math.min(step + 1, STEPS.length))
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось перейти к следующему этапу'))
    }
  }

  const handleGenerate = async (): Promise<void> => {
    const thematicError = (errorsByStep[5] ?? [])[0]
    if (thematicError) {
      toast.error(thematicError)
      return
    }
    const generationError = detail.generation_errors[0]
    if (generationError) {
      toast.error(generationError.message)
      return
    }
    try {
      await flush()
      await generateMutation.mutateAsync()
      toast.success('Файлы DOCX и PDF сформированы')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сформировать файлы'))
    }
  }

  const changeStep = async (step: number): Promise<void> => {
    try {
      await flush()
    } catch {
      // Ошибку сохранения уже покажет мутация; переключение не блокируем.
    }
    setStoredStep(step)
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <Button variant="ghost" size="sm" asChild className="-ml-2 mb-1">
            <Link to="/work-programs">
              <ArrowLeft className="h-4 w-4" />К списку программ
            </Link>
          </Button>
          <h1 className="text-2xl font-bold tracking-tight">
            {detail.discipline_index ? `${detail.discipline_index} ` : ''}
            {detail.discipline_name}
          </h1>
          <p className="text-sm text-muted-foreground">
            {detail.group_name ? `Группа ${detail.group_name} · ` : ''}
            {detail.spec_code} {detail.spec_name}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {detail.is_completed ? (
            <Badge variant="success" className="gap-1">
              <CheckCircle2 className="h-3 w-3" />
              Готов
            </Badge>
          ) : (
            <Badge variant="secondary">Черновик</Badge>
          )}
          {detail.is_completed &&
          detail.has_docx &&
          detail.docx_file_name &&
          detail.validation_errors.length === 0 ? (
            <DownloadWorkProgramFileButton
              workProgramId={detail.id}
              kind="docx"
              fileName={detail.docx_file_name}
            />
          ) : null}
          {detail.is_completed &&
          detail.has_pdf &&
          detail.pdf_file_name &&
          detail.validation_errors.length === 0 ? (
            <DownloadWorkProgramFileButton
              workProgramId={detail.id}
              kind="pdf"
              fileName={detail.pdf_file_name}
            />
          ) : null}
        </div>
      </div>

      <nav aria-label="Этапы рабочей программы" className="flex flex-wrap gap-2">
        {STEPS.map((step) => {
          const locked = step.number > detail.current_step
          const active = step.number === activeStep
          return (
            <button
              key={step.number}
              type="button"
              disabled={locked}
              onClick={() => void changeStep(step.number)}
              title={step.description}
              className={`flex items-center gap-2 rounded-md border px-3 py-2 text-sm transition-colors ${
                active
                  ? 'border-primary bg-primary text-primary-foreground'
                  : locked
                    ? 'cursor-not-allowed opacity-50'
                    : 'hover:bg-accent'
              }`}
            >
              {locked ? (
                <Lock className="h-3.5 w-3.5" />
              ) : (
                <span className="flex h-5 w-5 items-center justify-center rounded-full border text-[11px]">
                  {step.number}
                </span>
              )}
              <span className="hidden sm:inline">{step.title}</span>
            </button>
          )
        })}
      </nav>

      {/* Высота карточки не зависит от высоты экрана: страница скроллится целиком. */}
      <Card className="flex flex-col">
        <CardHeader className="shrink-0 border-b py-4">
          <h2 className="text-lg font-semibold">
            Этап {activeStep}. {STEPS[activeStep - 1]?.title}
          </h2>
          <p className="text-sm text-muted-foreground">{STEPS[activeStep - 1]?.description}</p>
        </CardHeader>
        <CardContent className="flex flex-col gap-4 p-4 sm:p-6">
          <div>{stepContent}</div>

          <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t pt-4">
            <Button
              type="button"
              variant="outline"
              disabled={activeStep <= 1}
              onClick={() => void changeStep(Math.max(activeStep - 1, 1))}
            >
              <ArrowLeft className="h-4 w-4" />
              Назад
            </Button>
            <div className="flex flex-wrap items-center gap-2">
              {samplesProcessing ? (
                <span className="text-xs text-muted-foreground">
                  ИИ обрабатывает загруженный файл — переход к следующему этапу будет доступен после
                  завершения
                </span>
              ) : null}
              {!isLastStep ? (
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => void handleNext()}
                  disabled={advanceMutation.isPending || !canLeaveCurrentStep}
                >
                  {advanceMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                  Далее
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : null}
              <Button
                type="button"
                onClick={() => void handleGenerate()}
                disabled={generateMutation.isPending || !canGenerate}
              >
                {generateMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <CheckCircle2 className="h-4 w-4" />
                )}
                Сформировать файлы
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
