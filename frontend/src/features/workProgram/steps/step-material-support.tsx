import { EditableTextList } from './editable-text-list'
import type { WorkProgramStepProps } from './types'

/** Этап 6: требования к материально-техническому обеспечению. */
export function StepMaterialSupport({
  detail,
  save,
  reportErrors,
}: WorkProgramStepProps): JSX.Element {
  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Перечислите специальные помещения, оборудование и технические средства, необходимые для
        реализации программы.
      </p>
      <EditableTextList
        items={detail.material_support}
        placeholder="Например, кабинет русского языка и литературы"
        addLabel="Добавить требование"
        errorMessage="Добавьте хотя бы одно требование"
        onChange={(items) => save({ material_support: items })}
        reportErrors={reportErrors}
      />
    </div>
  )
}
