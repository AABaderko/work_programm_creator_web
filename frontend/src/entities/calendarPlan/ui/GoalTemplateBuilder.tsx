import { useRef, useState } from 'react'
import { ArrowDown, ArrowUp, GripVertical, Plus, Trash2, X } from 'lucide-react'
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

interface DragInfo {
  p: number
  s: number
  id: string
}

interface DropTarget {
  p: number
  s: number
  before: boolean
}

/** Редактор шаблона цели в настройках: базовый текст, поля заполнения и
 * вариативные элементы. Элементы перетаскиваются мышкой (за «ручку»),
 * позиция вставки подсвечивается линией; абзацы перемещаются кнопками. */
export function GoalTemplateBuilder({
  template,
  onChange,
}: GoalTemplateBuilderProps): JSX.Element {
  const paragraphs = template.paragraphs
  const dragRef = useRef<DragInfo | null>(null)
  const [dropAt, setDropAt] = useState<DropTarget | null>(null)
  const dropAtRef = useRef<DropTarget | null>(null)

  const setDrop = (target: DropTarget | null) => {
    dropAtRef.current = target
    setDropAt(target)
  }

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

  /** Перестановка соседних абзацев (dir: -1 — вверх, 1 — вниз). */
  const moveParagraph = (paragraphIndex: number, dir: -1 | 1) => {
    const target = paragraphIndex + dir
    if (target < 0 || target >= paragraphs.length) return
    const next = [...paragraphs]
    const moved = next[paragraphIndex]
    const swap = next[target]
    if (!moved || !swap) return
    next[paragraphIndex] = swap
    next[target] = moved
    onChange({ paragraphs: next })
  }

  const updateSegment = (paragraphIndex: number, segmentIndex: number, patch: GoalSegment) => {
    const current = paragraphs[paragraphIndex]
    if (!current) return
    setSegments(
      paragraphIndex,
      current.map((s, i) => (i === segmentIndex ? patch : s)),
    )
  }

  /** Drag&drop: перенести перетаскиваемый элемент в указанную позицию вставки. */
  const dropSegmentInto = (target: DropTarget) => {
    const drag = dragRef.current
    dragRef.current = null
    setDrop(null)
    if (!drag) return
    const next = paragraphs.map((p) => [...p])
    const source = next[drag.p]
    if (!source) return
    const moved = source[drag.s]
    if (!moved) return
    source.splice(drag.s, 1)
    const targetParagraph = target.p
    let insertIndex = target.s
    if (targetParagraph === drag.p && insertIndex > drag.s) insertIndex -= 1
    const insertAt = target.before ? insertIndex : insertIndex + 1
    const destination = next[targetParagraph]
    if (!destination) return
    destination.splice(Math.min(insertAt, destination.length), 0, moved)
    // Опустевший абзац-источник убираем (кроме последнего).
    const emptied = next[drag.p]
    if (emptied && emptied.length === 0 && next.length > 1) {
      next.splice(drag.p, 1)
    }
    onChange({ paragraphs: next })
  }

  return (
    <div className="space-y-2">
      {paragraphs.map((segments, paragraphIndex) => (
        <div
          key={paragraphIndex}
          className="flex flex-wrap items-center gap-1"
          onDragOver={(e) => {
            // Только разрешаем drop на свободном месте абзаца: цель вставки
            // (и индикатор) остаётся прежней, чтобы не «мерцать» на gap'ах.
            if (dragRef.current !== null) e.preventDefault()
          }}
          onDrop={(e) => {
            if (!dragRef.current) return
            e.preventDefault()
            dropSegmentInto(
              dropAtRef.current ?? {
                p: paragraphIndex,
                s: segments.length,
                before: false,
              },
            )
          }}
        >
          {segments.map((segment, segmentIndex) => {
            const isDragging = dragRef.current?.id === segment.id
            const showLeft =
              dropAt?.p === paragraphIndex && dropAt.s === segmentIndex && dropAt.before
            const showRight =
              dropAt?.p === paragraphIndex && dropAt.s === segmentIndex && !dropAt.before
            return (
              <span key={segment.id} className="relative inline-flex items-center">
                {showLeft ? (
                  <span
                    className="absolute top-0 bottom-0 -left-1 w-0.5 rounded-full bg-primary"
                    aria-hidden
                  />
                ) : null}
                <SegmentEditor
                  segment={segment}
                  onUpdate={(patch) => updateSegment(paragraphIndex, segmentIndex, patch)}
                  onRemove={() => removeSegment(paragraphIndex, segmentIndex)}
                  isDragging={isDragging}
                  onDragStart={() => {
                    dragRef.current = { p: paragraphIndex, s: segmentIndex, id: segment.id }
                  }}
                  onDragEnd={() => {
                    dragRef.current = null
                    setDrop(null)
                  }}
                  onDragOverSegment={(before) => {
                    if (!dragRef.current) return
                    setDrop({ p: paragraphIndex, s: segmentIndex, before })
                  }}
                  onDropSegment={() => {
                    if (!dragRef.current) return
                    const target = dropAtRef.current ?? {
                      p: paragraphIndex,
                      s: segmentIndex,
                      before: false,
                    }
                    dropSegmentInto(target)
                  }}
                />
                {showRight ? (
                  <span
                    className="absolute top-0 bottom-0 -right-1 w-0.5 rounded-full bg-primary"
                    aria-hidden
                  />
                ) : null}
              </span>
            )
          })}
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
            <MoveButton
              icon={ArrowUp}
              onClick={() => moveParagraph(paragraphIndex, -1)}
              disabled={paragraphIndex === 0}
              label="Переместить абзац выше"
            />
            <MoveButton
              icon={ArrowDown}
              onClick={() => moveParagraph(paragraphIndex, 1)}
              disabled={paragraphIndex === paragraphs.length - 1}
              label="Переместить абзац ниже"
            />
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
  isDragging,
  onDragStart,
  onDragEnd,
  onDragOverSegment,
  onDropSegment,
}: {
  segment: GoalSegment
  onUpdate: (patch: GoalSegment) => void
  onRemove: () => void
  isDragging: boolean
  onDragStart: () => void
  onDragEnd: () => void
  /** Позиция вставки относительно элемента: before — левая половина. */
  onDragOverSegment: (before: boolean) => void
  onDropSegment: () => void
}): JSX.Element {
  const controls = (
    <span className="inline-flex items-center gap-0.5">
      <RemoveButton onClick={onRemove} />
    </span>
  )
  const body =
    segment.type === 'text' ? (
      <input
        type="text"
        value={segment.text ?? ''}
        onChange={(e) => onUpdate({ ...segment, text: e.target.value })}
        style={{ width: `${Math.max(6, (segment.text ?? '').length + 3)}ch` }}
        className="h-7 rounded-md border border-input bg-transparent px-1 text-center text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
        aria-label="Базовый текст шаблона"
      />
    ) : segment.type === 'fill' ? (
      <span
        className="inline-block h-7 border-b border-muted-foreground/60 px-2 text-sm"
        style={{ width: '6ch' }}
        title="Поле для заполнения"
      />
    ) : (
      <ChoiceEditor segment={segment} onUpdate={onUpdate} />
    )
  return (
    <span
      className={`inline-flex items-center gap-0.5 ${isDragging ? 'opacity-40' : ''}`}
      onDragOver={(e) => {
        e.preventDefault()
        e.stopPropagation()
        const rect = e.currentTarget.getBoundingClientRect()
        onDragOverSegment(e.clientX < rect.left + rect.width / 2)
      }}
      onDrop={(e) => {
        e.preventDefault()
        e.stopPropagation()
        onDropSegment()
      }}
    >
      <span
        draggable
        onDragStart={onDragStart}
        onDragEnd={onDragEnd}
        className="cursor-grab text-muted-foreground/40 hover:text-foreground active:cursor-grabbing"
        title="Перетащите, чтобы переместить элемент"
        aria-label="Переместить элемент"
      >
        <GripVertical className="h-3.5 w-3.5" />
      </span>
      {body}
      {controls}
    </span>
  )
}

function ChoiceEditor({
  segment,
  onUpdate,
}: {
  segment: GoalSegment
  onUpdate: (patch: GoalSegment) => void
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
  )
}

function MoveButton({
  icon: Icon,
  onClick,
  disabled,
  label,
}: {
  icon: typeof ArrowUp
  onClick: () => void
  disabled?: boolean
  label: string
}): JSX.Element {
  return (
    <button
      type="button"
      className="text-muted-foreground/60 hover:text-foreground disabled:pointer-events-none disabled:opacity-30"
      onClick={onClick}
      disabled={disabled}
      aria-label={label}
      title={label}
    >
      <Icon className="h-3 w-3" />
    </button>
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
