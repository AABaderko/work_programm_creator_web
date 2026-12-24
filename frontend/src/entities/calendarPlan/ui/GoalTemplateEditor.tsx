import { useEffect, useRef } from 'react'
import type { GoalData, GoalSegment, GoalTemplate } from '../types'

interface GoalTemplateEditorProps {
  template: GoalTemplate
  data: GoalData | null
  onChange?: (next: GoalData) => void
  /** Только просмотр: базовый текст и поля отображаются, ввод недоступен. */
  readOnly?: boolean
}

const fillClass =
  'inline-block border-b border-muted-foreground/50 bg-transparent px-0.5 pb-0.5 text-xs ' +
  'outline-none focus:border-foreground'

/** Вариативный элемент: акцентный фон темы + скругление (в документе — только текст). */
const choiceClass =
  'inline-block appearance-none rounded-md bg-accent px-2 py-0.5 text-xs text-accent-foreground ' +
  'outline-none hover:bg-accent/80'

function fillWidth(value: string): string {
  // Ширина по самой длинной строке содержимого; длинный текст переносится, а не скрывается.
  const longest = value.split('\n').reduce((max, line) => Math.max(max, line.length), 0)
  return `${Math.max(4, Math.min(longest + 1, 40))}ch`
}

/** Поле цели: растёт по высоте под содержимое, длинный текст переносится на новую строку. */
function FillField({
  value,
  readOnly,
  onFill,
}: {
  value: string
  readOnly: boolean
  onFill: (value: string) => void
}): JSX.Element {
  const ref = useRef<HTMLTextAreaElement>(null)
  const resize = () => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${el.scrollHeight}px`
  }
  useEffect(() => {
    resize()
  }, [value])

  return (
    <textarea
      ref={ref}
      rows={1}
      wrap="soft"
      className={fillClass + ' resize-none overflow-hidden'}
      style={{ width: fillWidth(value) }}
      value={value}
      readOnly={readOnly}
      onChange={(e) => onFill(e.target.value)}
      aria-label="Поле цели"
    />
  )
}

function Segment({
  segment,
  data,
  readOnly,
  onFill,
  onChoice,
}: {
  segment: GoalSegment
  data: GoalData
  readOnly: boolean
  onFill: (id: string, value: string) => void
  onChoice: (id: string, value: string) => void
}) {
  if (segment.type === 'text') {
    return <span className="px-1">{(segment.text ?? '').trim()}</span>
  }
  if (segment.type === 'fill') {
    return (
      <FillField
        value={data.fills[segment.id] ?? ''}
        readOnly={readOnly}
        onFill={(value) => onFill(segment.id, value)}
      />
    )
  }
  const options = segment.options ?? []
  const selected = data.choices[segment.id] ?? options[0] ?? ''
  if (readOnly) {
    return <span className="px-1">{selected}</span>
  }
  return (
    <select
      className={choiceClass}
      style={{ width: `${Math.max(8, selected.length + 3)}ch` }}
      value={selected}
      onChange={(e) => onChoice(segment.id, e.target.value)}
      aria-label="Вариант цели"
    >
      {options.map((option) => (
        <option key={option} value={option}>
          {option}
        </option>
      ))}
    </select>
  )
}

/** Шаблон цели: базовый текст с полями заполнения и выбором вариантов.

 * Поля заполнения и выбор отображаются как часть текста — только нижняя полоса
 * (в сформированном документе КТП полос нет).
 */
export function GoalTemplateEditor({
  template,
  data,
  onChange,
  readOnly = false,
}: GoalTemplateEditorProps): JSX.Element {
  const filled: GoalData = {
    fills: data?.fills ?? {},
    choices: data?.choices ?? {},
  }
  const onFill = (id: string, value: string) =>
    onChange?.({ fills: { ...filled.fills, [id]: value }, choices: filled.choices })
  const onChoice = (id: string, value: string) =>
    onChange?.({ fills: filled.fills, choices: { ...filled.choices, [id]: value } })

  return (
    <div className="space-y-1 text-xs leading-5">
      {template.paragraphs.map((segments, paragraphIndex) => (
        <div key={paragraphIndex} className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
          {segments.map((segment) => (
            <Segment
              key={segment.id}
              segment={segment}
              data={filled}
              readOnly={readOnly}
              onFill={onFill}
              onChoice={onChoice}
            />
          ))}
        </div>
      ))}
    </div>
  )
}
