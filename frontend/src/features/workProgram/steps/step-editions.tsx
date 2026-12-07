import { EditableTextList } from './editable-text-list'
import type { WorkProgramStepProps } from './types'

/** Этап 7: основные печатные и электронные издания. */
export function StepEditions({ detail, save, reportErrors }: WorkProgramStepProps): JSX.Element {
  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Перечислите основные печатные и электронные издания, доступные обучающимся.
      </p>
      <EditableTextList
        items={detail.editions}
        placeholder="Например, Русский язык: учебник для СПО"
        addLabel="Добавить издание"
        errorMessage="Добавьте хотя бы одно издание"
        onChange={(items) => save({ editions: items })}
        reportErrors={reportErrors}
      />
    </div>
  )
}
