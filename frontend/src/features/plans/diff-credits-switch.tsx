import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { useUpdateEducationalPlanMutation } from '@/entities/educationalPlan/hooks'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { Label } from '@/shared/ui/label'
import { Switch } from '@/shared/ui/switch'

interface DiffCreditsSwitchProps {
  plan: EducationalPlan
  /** Заблокировать, если у пользователя нет прав на управление планом. */
  disabled?: boolean
}

/**
 * Переключатель «Обязательные дифференцированные зачеты».
 *
 * Если включен (по умолчанию), то при не указанных в учебном плане часах
 * промежуточной аттестации последняя лекция дисциплины идет в счет
 * дифференцированного зачета, а не лекций.
 */
export function DiffCreditsSwitch({ plan, disabled = false }: DiffCreditsSwitchProps): JSX.Element {
  const updateMutation = useUpdateEducationalPlanMutation()
  const checkboxId = `diff-credits-${plan.id}`

  const handleToggle = async (value: boolean): Promise<void> => {
    try {
      await updateMutation.mutateAsync({
        id: plan.id,
        payload: { mandatory_diff_credits: value },
      })
      toast.success(
        value
          ? 'Обязательные дифференцированные зачеты включены'
          : 'Обязательные дифференцированные зачеты выключены',
      )
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить переключатель'))
    }
  }

  return (
    <div className="flex items-center gap-2 rounded-md border px-3 py-2">
      <Switch
        id={checkboxId}
        checked={plan.mandatory_diff_credits}
        onCheckedChange={(value) => void handleToggle(value)}
        disabled={disabled || updateMutation.isPending}
      />
      <Label htmlFor={checkboxId} className="text-sm font-medium">
        Обязательные дифференцированные зачеты
      </Label>
    </div>
  )
}
