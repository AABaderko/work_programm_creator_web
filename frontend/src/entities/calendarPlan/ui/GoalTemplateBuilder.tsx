import { useState } from 'react'
import { Plus, Trash2, X } from 'lucide-react'
import type { GoalSegment, GoalTemplate } from '../types'

interface GoalTemplateBuilderProps {
  template: GoalTemplate
  onChange: (next: GoalTemplate) => void
}

function newId(prefix: string): string {
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`
}

/** Кнопки добавления элементов и абзаца: единый размер; «абзац» выделен цветом темы. */
const addButtonClass =
  'rounded-md border px-1.5 py-0.5 text-xs text-muted-foreground hover:bg-accent'

/** Редактор шаблона цели в настройках: базовый текст, поля заполнения и
 * вариативные элементы. Поля и варианты добавляет пользователь. */
export function GoalTemplateBuilder({
  template,
  onChange,
}: GoalTemplateBuilderProps): JSX.Element {
  const paragraphs = template.paragraphs

  const setSegments = (paragraphIndex: number, segments: GoalSegment[]) => {
    onChange({
      paragraphs: paragraphs.map((p, i) => (i === paragraphIndex ? segments : p)),
    })
  }

  const addSegment = (paragraphIndex: number, segment: GoalSegment) => {
    const current = paragraphs[paragraphIndex]
    if (!current) return
    setSegments(paragraphIndex, [...current, segment])
  }

  const removeSegment = (paragraphIndex: number, segmentIndex: number) => {
    const current = paragraphs[paragraphIndex]
    if (!current) return
    const segments = current.filter((_, i) => i !== segmentIndex)
    if (segments.length === 0) {
      // Последний сегмент абзаца: удаляем абзац, но не последний.
      const next = paragraphs.filter((_, i) => i !== paragraphIndex)
      if (next.length > 0) onChange({ paragraphs: next })
      return
    }
    setSegments(paragraphIndex, segments)
  }

  const removeParagraph = (paragraphIndex: number) => {
    if (paragraphs.length <= 1) return
    onChange({ paragraphs: paragraphs.filter((_, i) => i !== paragraphIndex) })
  }

  const updateSegment = (paragraphIndex: number, segmentIndex: number, patch: GoalSegment) => {
    const current = paragraphs[paragraphIndex]
    if (!current) return
    setSegments(
      paragraphIndex,
      current.map((s, i) => (i === segmentIndex ? patch : s)),
    )
  }

  return (
    <div className="space-y-2">
      {paragraphs.map((segments, paragraphIndex) => (
        <div key={paragraphIndex} className="flex flex-wrap items-center gap-1">
          {segments.map((segment, segmentIndex) => (
            <SegmentEditor
              key={segment.id}
              segment={segment}
              onUpdate={(patch) => updateSegment(paragraphIndex, segmentIndex, patch)}
              onRemove={() => removeSegment(paragraphIndex, segmentIndex)}
            />
          ))}
          <span className="ml-1 inline-flex items-center gap-1">
            <button
              type="button"
              className={addButtonClass}
              onClick={() =>
                addSegment(paragraphIndex, {
                  id: newId('text'),
                  type: 'text',
                  text: '',
                })
              }
              title="Добавить базовый текст"
            >
              <Plus className="mr-0.5 inline h-3 w-3" />
              текст
            </button>
            <button
              type="button"
              className={addButtonClass}
              onClick={() =>
                addSegment(paragraphIndex, { id: newId('fill'), type: 'fill' })
              }
              title="Добавить поле для заполнения"
            >
              <Plus className="mr-0.5 inline h-3 w-3" />
              поле
            </button>
            <button
              type="button"
              className={addButtonClass}
              onClick={() =>
                addSegment(paragraphIndex, {
                  id: newId('choice'),
                  type: 'choice',
                  options: ['Вариант 1', 'Вариант 2'],
                })
              }
              title="Добавить вариативный элемент (выбор одного варианта)"
            >
              <Plus className="mr-0.5 inline h-3 w-3" />
              вариант
            </button>
            <button
              type="button"
              className="text-muted-foreground/60 hover:text-destructive disabled:opacity-30"
              disabled={paragraphs.length <= 1}
              onClick={() => removeParagraph(paragraphIndex)}
              aria-label="Удалить абзац"
              title="Удалить абзац"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </span>
        </div>
      ))}
      <button
        type="button"
        className={addButtonClass + ' bg-secondary text-secondary-foreground hover:bg-secondary/80'}
        onClick={() => onChange({ paragraphs: [...paragraphs, []] })}
      >
        <Plus className="mr-0.5 inline h-3 w-3" />
        абзац
      </button>
    </div>
  )
}

function SegmentEditor({
  segment,
  onUpdate,
  onRemove,
}: {
  segment: GoalSegment
  onUpdate: (patch: GoalSegment) => void
  onRemove: () => void
}) {
  if (segment.type === 'text') {
    const text = segment.text ?? ''
    return (
      <span className="inline-flex items-center gap-0.5">
        <input
          type="text"
          value={text}
          onChange={(e) => onUpdate({ ...segment, text: e.target.value })}
          style={{ width: `${Math.max(6, text.length + 3)}ch` }}
          className="h-7 rounded-md border border-input bg-transparent px-1 text-center text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
          aria-label="Базовый текст шаблона"
        />
        <RemoveButton onClick={onRemove} />
      </span>
    )
  }
  if (segment.type === 'fill') {
    return (
      <span className="inline-flex items-center gap-0.5">
        <span
          className="inline-block h-7 border-b border-muted-foreground/60 px-2 text-sm"
          style={{ width: '6ch' }}
          title="Поле для заполнения"
        />
        <RemoveButton onClick={onRemove} />
      </span>
    )
  }
  return <ChoiceEditor segment={segment} onUpdate={onUpdate} onRemove={onRemove} />
}

function ChoiceEditor({
  segment,
  onUpdate,
  onRemove,
}: {
  segment: GoalSegment
  onUpdate: (patch: GoalSegment) => void
  onRemove: () => void
}) {
  const options = segment.options ?? []
  const [raw, setRaw] = useState(options.join(', '))

  const commit = () => {
    const parsed = raw
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    if (parsed.length > 0) {
      onUpdate({ ...segment, options: parsed })
      setRaw(parsed.join(', '))
    } else {
      setRaw(options.join(', '))
    }
  }

  return (
    <span className="inline-flex items-center gap-0.5">
      <input
        type="text"
        value={raw}
        onChange={(e) => setRaw(e.target.value)}
        onBlur={commit}
        style={{ width: `${Math.max(10, raw.length + 2)}ch` }}
        className="h-7 rounded-md bg-accent px-2 text-sm text-accent-foreground outline-none"
        title="Варианты через запятую (в документе отображается только выбранный)"
        aria-label="Варианты выбора"
      />
      <RemoveButton onClick={onRemove} />
    </span>
  )
}

function RemoveButton({ onClick }: { onClick: () => void }): JSX.Element {
  return (
    <button
      type="button"
      className="text-muted-foreground/60 hover:text-destructive"
      onClick={onClick}
      aria-label="Удалить элемент шаблона"
    >
      <X className="h-3 w-3" />
    </button>
  )
}
