import { Fragment, useEffect, useMemo, useState } from 'react'
import type { DragEvent as ReactDragEvent } from 'react'
import {
  ArrowDown,
  ArrowUp,
  ChevronDown,
  ChevronRight,
  GripVertical,
  Plus,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { toast } from 'sonner'
import type { Section, ThemeEntryKind } from '@/entities/workProgram/types'
import { AutoGrowTextarea } from '@/shared/ui/auto-grow-textarea'
import { cn } from '@/shared/lib/utils'
import { badgeVariants } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/shared/ui/dropdown-menu'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Switch } from '@/shared/ui/switch'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import type { WorkProgramStepProps } from './types'

type AddableKind = Exclude<ThemeEntryKind, 'content'>

const ADDABLE_KINDS: readonly AddableKind[] = ['lecture', 'practice', 'lab', 'self_study']

interface LocalEntry {
  key: string
  kind: AddableKind
  title: string
  hours: number
}

interface LocalTheme {
  key: string
  title: string
  // Часы темы без занятий: перенесённая строка «Содержание».
  baseHours: number
  competencyCodes: string[]
  entries: LocalEntry[]
}

interface LocalSection {
  key: string
  semester: number
  title: string
  themes: LocalTheme[]
}

interface RemainingRow {
  key: string
  label: string
  hours: number
  moved_from?: string[]
}

interface KindHours {
  lecture: number
  practice: number
  lab: number
  self_study: number
}

let keySequence = 0

function nextKey(): string {
  keySequence += 1
  return `local-${keySequence}`
}

const ZERO_KINDS: KindHours = { lecture: 0, practice: 0, lab: 0, self_study: 0 }

const KIND_LABELS: Record<AddableKind, string> = {
  lecture: 'Лекционное занятие',
  practice: 'Практическое занятие',
  lab: 'Лабораторное занятие',
  self_study: 'Самостоятельная работа',
}

const KIND_SHORT_LABELS: Record<AddableKind, string> = {
  lecture: 'лекции',
  practice: 'практические',
  lab: 'лабораторные',
  self_study: 'самостоятельные',
}

const KIND_GENITIVE_LABELS: Record<AddableKind, string> = {
  lecture: 'лекций',
  practice: 'практических занятий',
  lab: 'лабораторных занятий',
  self_study: 'самостоятельных работ',
}

const KIND_ORDER: Record<AddableKind, number> = {
  lecture: 0,
  practice: 1,
  lab: 2,
  self_study: 3,
}

function createEntry(kind: AddableKind, hours: number): LocalEntry {
  return { key: nextKey(), kind, title: '', hours }
}

function createTheme(competencyCodes: string[]): LocalTheme {
  return { key: nextKey(), title: '', baseHours: 0, competencyCodes, entries: [] }
}

function createSection(semester: number): LocalSection {
  return { key: nextKey(), semester, title: '', themes: [] }
}

function fromDetail(sections: Section[], allCodes: string[]): LocalSection[] {
  return sections.map((section) => ({
    key: section.id,
    semester: section.semester,
    title: section.title,
    themes: section.themes.map((theme) => {
      // Записи «Содержание» у тем больше нет: их часы уходят в базовые часы темы.
      let baseHours = theme.total_hours
      const entries: LocalEntry[] = []
      for (const entry of theme.entries) {
        if (entry.kind === 'content') {
          baseHours += entry.hours
          continue
        }
        entries.push({
          key: entry.id,
          kind: entry.kind,
          title: entry.title ?? '',
          hours: entry.hours,
        })
      }
      return {
        key: theme.id,
        title: theme.title,
        baseHours,
        competencyCodes:
          theme.competency_codes.length > 0 ? [...theme.competency_codes] : [...allCodes],
        entries,
      }
    }),
  }))
}

function toPayload(sections: LocalSection[]): Array<{
  semester: number
  title: string
  themes: Array<{
    title: string
    content: null
    total_hours: number
    competency_codes: string[]
    entries: Array<{ kind: AddableKind; title: string; hours: number }>
  }>
}> {
  return sections
    .filter((section) => section.title.trim().length > 0)
    .map((section) => ({
      semester: section.semester,
      title: section.title.trim(),
      themes: section.themes
        .filter((theme) => theme.title.trim().length > 0)
        .map((theme) => ({
          title: theme.title.trim(),
          content: null as null,
          total_hours: theme.baseHours,
          competency_codes: theme.competencyCodes,
          entries: theme.entries
            .filter((entry) => entry.title.trim().length > 0)
            .map((entry) => ({
              kind: entry.kind,
              title: entry.title.trim(),
              hours: entry.hours,
            })),
        })),
    }))
}

function themeHours(theme: LocalTheme): number {
  return theme.baseHours + theme.entries.reduce((sum, entry) => sum + entry.hours, 0)
}

function orderedSections(sections: LocalSection[]): LocalSection[] {
  return [...sections].sort((left, right) => left.semester - right.semester)
}

function sortedEntries(entries: LocalEntry[]): LocalEntry[] {
  return [...entries].sort((left, right) => KIND_ORDER[left.kind] - KIND_ORDER[right.kind])
}

function courseProjectLabel(attestationType: string | null): string {
  if (attestationType === 'работа') return 'Курсовая работа'
  if (attestationType === 'проект') return 'Курсовой проект'
  return 'Курсовое проектирование'
}

interface AutoGrowFieldProps {
  value: string
  placeholder: string
  ariaLabel: string
  invalid?: boolean
  onChange: (value: string) => void
}

/** Многострочное поле, которое растёт по высоте вместе с текстом. */
function AutoGrowField({
  value,
  placeholder,
  ariaLabel,
  invalid,
  onChange,
}: AutoGrowFieldProps): JSX.Element {
  return (
    <AutoGrowTextarea
      value={value}
      placeholder={placeholder}
      aria-label={ariaLabel}
      className={cn(
        'min-h-8 py-1.5',
        invalid ? 'border-destructive focus-visible:ring-destructive' : '',
      )}
      onChange={(event) => onChange(event.target.value)}
    />
  )
}

/** Этап 5: тематический план с разделами, темами и занятиями. */
export function StepThemes({ detail, save, reportErrors }: WorkProgramStepProps): JSX.Element {
  const semesterOptions = useMemo(() => {
    const numbers = detail.discipline_semesters.map((semester) => semester.number)
    return numbers.length > 0 ? [...numbers].sort((left, right) => left - right) : [1]
  }, [detail.discipline_semesters])

  const allCompetencyCodes = useMemo(
    () => detail.competencies.map((competency) => competency.index),
    [detail.competencies],
  )

  const [sections, setSections] = useState<LocalSection[]>(() =>
    fromDetail(detail.sections, allCompetencyCodes),
  )
  const [selectedSemester, setSelectedSemester] = useState<number>(() => semesterOptions[0] ?? 1)
  const [showAllSemesters, setShowAllSemesters] = useState(false)
  const [collapsedSections, setCollapsedSections] = useState<ReadonlySet<string>>(new Set())
  const [collapsedThemes, setCollapsedThemes] = useState<ReadonlySet<string>>(new Set())
  // Drag&drop: что тащим и над каким приёмником парим (для подсветки).
  type DragInfo =
    | { kind: 'section'; sectionKey: string }
    | { kind: 'theme'; sectionKey: string; themeKey: string }
    | { kind: 'entry'; sectionKey: string; themeKey: string; entryKey: string }
  const [dragging, setDragging] = useState<DragInfo | null>(null)
  const [dropHint, setDropHint] = useState<string | null>(null)

  const toggleSectionCollapsed = (key: string): void => {
    setCollapsedSections((current) => {
      const next = new Set(current)
      if (next.has(key)) {
        next.delete(key)
      } else {
        next.add(key)
      }
      return next
    })
  }

  const toggleThemeCollapsed = (key: string): void => {
    setCollapsedThemes((current) => {
      const next = new Set(current)
      if (next.has(key)) {
        next.delete(key)
      } else {
        next.add(key)
      }
      return next
    })
  }

  const limits = useMemo(() => {
    const result = new Map<number, number>()
    for (const semester of detail.discipline_semesters) {
      // «Итого» учебного плана — аудиторные часы; самостоятельная работа
      // и индивидуальный проект хранятся отдельно и тоже входят в часы семестра.
      const audited = semester.theory_hours + semester.practice_hours + semester.lab_hours
      const selfStudy = semester.self_study_hours
      const individualProject = semester.individual_project_hours ?? 0
      const known = audited + selfStudy + individualProject
      result.set(
        semester.number,
        semester.total_hours >= known && semester.total_hours > 0
          ? semester.total_hours
          : semester.total_hours + selfStudy + individualProject,
      )
    }
    return result
  }, [detail.discipline_semesters])

  // Часы по видам занятий, доступные в семестре по учебному плану.
  const kindComponents = useMemo(() => {
    const result = new Map<number, KindHours>()
    for (const semester of detail.discipline_semesters) {
      result.set(semester.number, {
        lecture: semester.theory_hours,
        practice: semester.practice_hours,
        lab: semester.lab_hours,
        // Индивидуальный проект учитывается вместе с самостоятельной работой.
        self_study: semester.self_study_hours + (semester.individual_project_hours ?? 0),
      })
    }
    return result
  }, [detail.discipline_semesters])

  const ordered = useMemo(() => orderedSections(sections), [sections])

  // Сколько часов каждого вида уже распределено по темам и занятиям семестра.
  const kindUsed = useMemo(() => {
    const result = new Map<number, KindHours>()
    for (const section of ordered) {
      const used: KindHours = { ...(result.get(section.semester) ?? ZERO_KINDS) }
      for (const theme of section.themes) {
        used.lecture += theme.baseHours
        for (const entry of theme.entries) {
          used[entry.kind] += entry.hours
        }
      }
      result.set(section.semester, used)
    }
    return result
  }, [ordered])

  const kindRemaining = (semester: number, kind: AddableKind): number => {
    const component = kindComponents.get(semester)?.[kind] ?? 0
    const used = kindUsed.get(semester)?.[kind] ?? 0
    return Math.max(0, component - used)
  }

  const kindAvailable = (semester: number): boolean =>
    ADDABLE_KINDS.some((kind) => kindRemaining(semester, kind) > 0)

  const numbering = useMemo(() => {
    const sectionNumber = new Map<string, number>()
    const themeNumber = new Map<string, string>()
    const entryLabel = new Map<string, string>()
    let practiceNumber = 0
    let labNumber = 0
    ordered.forEach((section, sectionIndex) => {
      sectionNumber.set(section.key, sectionIndex + 1)
      section.themes.forEach((theme, themeIndex) => {
        themeNumber.set(theme.key, `${sectionIndex + 1}.${themeIndex + 1}`)
        for (const entry of theme.entries) {
          if (entry.kind === 'practice') {
            practiceNumber += 1
            entryLabel.set(entry.key, `Практическая работа ${practiceNumber}`)
          } else if (entry.kind === 'lab') {
            labNumber += 1
            entryLabel.set(entry.key, `Лабораторная работа ${labNumber}`)
          } else {
            entryLabel.set(entry.key, KIND_LABELS[entry.kind])
          }
        }
      })
    })
    return { sectionNumber, themeNumber, entryLabel }
  }, [ordered])

  const semesterTotals = useMemo(() => {
    const totals = new Map<number, number>()
    for (const section of ordered) {
      const total = section.themes.reduce((sum, theme) => sum + themeHours(theme), 0)
      totals.set(section.semester, (totals.get(section.semester) ?? 0) + total)
    }
    return totals
  }, [ordered])

  const themesTotal = useMemo(
    () => Array.from(semesterTotals.values()).reduce((sum, total) => sum + total, 0),
    [semesterTotals],
  )

  const remainingRows = useMemo<RemainingRow[]>(() => {
    const byKey = new Map(detail.hours.rows.map((row) => [row.key, row.hours]))
    const result: RemainingRow[] = []
    const courseProject = byKey.get('course_project') ?? 0
    if (courseProject > 0) {
      result.push({
        key: 'course_project',
        label: courseProjectLabel(detail.hours.attestation_type),
        hours: courseProject,
      })
    }
    const consultations = byKey.get('consultations') ?? 0
    if (consultations > 0) {
      result.push({ key: 'consultations', label: 'Консультации', hours: consultations })
    }
    // Промежуточная аттестация разбита по типам учебного плана:
    // «Промежуточная аттестация (Экзамен)», «Промежуточная аттестация (Зачет)» и т.д.
    if (detail.hours.attestation_rows.length > 0) {
      for (const row of detail.hours.attestation_rows) {
        if (row.hours > 0) {
          result.push({
            key: row.key,
            label: row.label,
            hours: row.hours,
            moved_from: row.moved_from,
          })
        }
      }
      return result
    }
    const attestation = byKey.get('attestation') ?? 0
    if (attestation > 0) {
      result.push({
        key: 'attestation',
        label: 'Промежуточная аттестация',
        hours: attestation,
      })
    }
    return result
  }, [detail.hours])

  const remainingTotal = useMemo(
    () => remainingRows.reduce((sum, row) => sum + row.hours, 0),
    [remainingRows],
  )

  const movedSources = useMemo(() => {
    const sources = new Set<string>()
    for (const row of remainingRows) {
      for (const source of row.moved_from ?? []) {
        sources.add(source)
      }
    }
    return Array.from(sources)
  }, [remainingRows])

  const specifiedTotal = themesTotal + remainingTotal
  const requiredTotal = detail.discipline_total_hours
  // На темы можно задать не все часы дисциплины: часть занимают
  // курсовое проектирование, консультации и промежуточная аттестация.
  const distributableTotal = requiredTotal - remainingTotal
  const difference = requiredTotal - specifiedTotal

  const errors = useMemo(() => {
    const list: string[] = []
    for (const [semester, total] of semesterTotals) {
      const limit = limits.get(semester)
      if (limit === undefined) {
        list.push(`Семестр ${semester} отсутствует в учебном плане`)
      } else if (total > limit) {
        list.push(`Семестр ${semester}: указано ${total} ч, а в плане ${limit} ч`)
      }
    }
    if (specifiedTotal > requiredTotal) {
      list.push(`Всего по темам ${specifiedTotal} ч, а максимум по дисциплине ${requiredTotal} ч`)
    }
    // При превышении указываем, часы каких именно видов занятий превышены.
    for (const [semester, used] of kindUsed) {
      const components = kindComponents.get(semester)
      if (!components) continue
      for (const kind of ADDABLE_KINDS) {
        const planned = components[kind]
        const usedHours = used[kind]
        if (usedHours > planned) {
          list.push(
            `Семестр ${semester}: превышены часы ${KIND_GENITIVE_LABELS[kind]} — указано ${usedHours} ч, а в плане ${planned} ч`,
          )
        }
      }
    }
    // Поля без текста не сохраняются — предупреждаем пользователя.
    for (const section of ordered) {
      if (!section.title.trim()) {
        list.push('Раздел без названия не сохранится — добавьте текст')
      }
      for (const theme of section.themes) {
        if (!theme.title.trim()) {
          list.push('Тема без названия не сохранится — добавьте текст')
        }
        for (const entry of theme.entries) {
          if (!entry.title.trim()) {
            list.push('Занятие без названия не сохранится — добавьте текст')
          }
        }
      }
    }
    return list
  }, [ordered, semesterTotals, limits, kindUsed, kindComponents, specifiedTotal, requiredTotal])

  useEffect(() => {
    reportErrors(errors)
  }, [errors, reportErrors])
  // Пока тащим элемент, показываем все семестры — иначе некуда перетаскивать.
  useEffect(() => {
    if (dragging !== null && !showAllSemesters) setShowAllSemesters(true)
  }, [dragging, showAllSemesters])
  // Автопрокрутка страницы при перетаскивании у верхней/нижней границы экрана.
  useEffect(() => {
    if (dragging === null) return
    const autoScroll = (event: DragEvent): void => {
      const margin = 100
      if (event.clientY < margin) {
        window.scrollBy(0, -24)
      } else if (window.innerHeight - event.clientY < margin) {
        window.scrollBy(0, 24)
      }
    }
    document.addEventListener('dragover', autoScroll)
    return () => document.removeEventListener('dragover', autoScroll)
  }, [dragging])
  const handleDragStart =
    (info: DragInfo) =>
    (event: ReactDragEvent): void => {
      setDragging(info)
      event.dataTransfer.effectAllowed = 'move'
      // text/plain обязателен для Firefox, иначе перенос не начнётся.
      event.dataTransfer.setData('text/plain', info.kind)
    }
  const handleDragOver =
    (targetKey: string, valid: boolean) =>
    (event: ReactDragEvent): void => {
      if (!dragging || !valid) return
      event.preventDefault()
      event.dataTransfer.dropEffect = 'move'
      if (dropHint !== targetKey) setDropHint(targetKey)
    }
  const handleDrop =
    (valid: boolean, apply: () => void) =>
    (event: ReactDragEvent): void => {
      if (!dragging || !valid) return
      event.preventDefault()
      setDragging(null)
      setDropHint(null)
      apply()
    }
  const handleDragEnd = (): void => {
    setDragging(null)
    setDropHint(null)
  }
  const isDropActive = (targetKey: string): boolean => dropHint === targetKey && dragging !== null

  const persist = (next: LocalSection[]): void => {
    setSections(next)
    save({ sections: toPayload(next) })
  }

  const updateSection = (sectionKey: string, patch: Partial<LocalSection>): void => {
    persist(
      sections.map((section) => (section.key === sectionKey ? { ...section, ...patch } : section)),
    )
  }

  const addSection = (semester: number): void => {
    const section = createSection(semester)
    const list = [...sections]
    let insertAt = list.length
    for (let index = list.length - 1; index >= 0; index -= 1) {
      if (list[index]?.semester === semester) {
        insertAt = index + 1
        break
      }
    }
    if (insertAt === list.length) {
      const firstAfter = list.findIndex((item) => item.semester > semester)
      insertAt = firstAfter === -1 ? list.length : firstAfter
    }
    list.splice(insertAt, 0, section)
    persist(list)
    setSelectedSemester(semester)
  }

  const removeSection = (sectionKey: string): void => {
    persist(sections.filter((section) => section.key !== sectionKey))
  }

  const moveSection = (sectionKey: string, direction: -1 | 1): void => {
    const list = [...ordered]
    const index = list.findIndex((section) => section.key === sectionKey)
    const target = index + direction
    if (index === -1 || target < 0 || target >= list.length) return
    const current = list[index]
    const neighbour = list[target]
    if (!current || !neighbour || current.semester !== neighbour.semester) return
    list[index] = neighbour
    list[target] = current
    persist(list)
  }

  const updateTheme = (
    sectionKey: string,
    themeKey: string,
    updater: (theme: LocalTheme) => LocalTheme,
  ): void => {
    persist(
      sections.map((section) =>
        section.key === sectionKey
          ? {
              ...section,
              themes: section.themes.map((theme) =>
                theme.key === themeKey ? updater(theme) : theme,
              ),
            }
          : section,
      ),
    )
  }

  const addTheme = (sectionKey: string): void => {
    const theme = createTheme([...allCompetencyCodes])
    persist(
      sections.map((section) =>
        section.key === sectionKey ? { ...section, themes: [...section.themes, theme] } : section,
      ),
    )
  }

  const removeTheme = (sectionKey: string, themeKey: string): void => {
    persist(
      sections.map((section) =>
        section.key === sectionKey
          ? { ...section, themes: section.themes.filter((theme) => theme.key !== themeKey) }
          : section,
      ),
    )
  }

  const moveTheme = (sectionKey: string, themeKey: string, direction: -1 | 1): void => {
    persist(
      sections.map((section) => {
        if (section.key !== sectionKey) return section
        const themes = [...section.themes]
        const index = themes.findIndex((theme) => theme.key === themeKey)
        const target = index + direction
        if (index === -1 || target < 0 || target >= themes.length) return section
        const current = themes[index]
        const neighbour = themes[target]
        if (!current || !neighbour) return section
        themes[index] = neighbour
        themes[target] = current
        return { ...section, themes }
      }),
    )
  }

  const addEntry = (
    sectionKey: string,
    themeKey: string,
    kind: AddableKind,
    hours: number,
  ): void => {
    updateTheme(sectionKey, themeKey, (theme) => ({
      ...theme,
      entries: [...theme.entries, createEntry(kind, hours)],
    }))
  }

  const updateEntry = (
    sectionKey: string,
    themeKey: string,
    entryKey: string,
    patch: Partial<LocalEntry>,
  ): void => {
    updateTheme(sectionKey, themeKey, (theme) => ({
      ...theme,
      entries: theme.entries.map((entry) =>
        entry.key === entryKey ? { ...entry, ...patch } : entry,
      ),
    }))
  }

  const removeEntry = (sectionKey: string, themeKey: string, entryKey: string): void => {
    updateTheme(sectionKey, themeKey, (theme) => ({
      ...theme,
      entries: theme.entries.filter((entry) => entry.key !== entryKey),
    }))
  }
  /** Перенос занятия в другую тему (другого раздела или семестра). */
  const moveEntryToTheme = (
    fromSectionKey: string,
    fromThemeKey: string,
    entryKey: string,
    toSectionKey: string,
    toThemeKey: string,
  ): void => {
    if (fromSectionKey === toSectionKey && fromThemeKey === toThemeKey) return
    const source = sections.find((section) => section.key === fromSectionKey)
    const sourceTheme = source?.themes.find((theme) => theme.key === fromThemeKey)
    const entry = sourceTheme?.entries.find((item) => item.key === entryKey)
    if (!entry) return
    persist(
      sections.map((section) => {
        if (section.key === fromSectionKey && section.key === toSectionKey) {
          return {
            ...section,
            themes: section.themes.map((theme) => {
              if (theme.key === fromThemeKey) {
                return { ...theme, entries: theme.entries.filter((item) => item.key !== entryKey) }
              }
              if (theme.key === toThemeKey) {
                return { ...theme, entries: [...theme.entries, entry] }
              }
              return theme
            }),
          }
        }
        if (section.key === fromSectionKey) {
          return {
            ...section,
            themes: section.themes.map((theme) =>
              theme.key === fromThemeKey
                ? { ...theme, entries: theme.entries.filter((item) => item.key !== entryKey) }
                : theme,
            ),
          }
        }
        if (section.key === toSectionKey) {
          return {
            ...section,
            themes: section.themes.map((theme) =>
              theme.key === toThemeKey ? { ...theme, entries: [...theme.entries, entry] } : theme,
            ),
          }
        }
        return section
      }),
    )
  }
  /** Перенос темы в другой раздел (в том числе другого семестра). */
  const moveThemeToSection = (
    fromSectionKey: string,
    themeKey: string,
    toSectionKey: string,
  ): void => {
    if (fromSectionKey === toSectionKey) return
    const source = sections.find((section) => section.key === fromSectionKey)
    const theme = source?.themes.find((item) => item.key === themeKey)
    if (!theme) return
    persist(
      sections.map((section) => {
        if (section.key === fromSectionKey) {
          return { ...section, themes: section.themes.filter((item) => item.key !== themeKey) }
        }
        if (section.key === toSectionKey) {
          return { ...section, themes: [...section.themes, theme] }
        }
        return section
      }),
    )
  }
  /** Перенос раздела в другой семестр. */
  const moveSectionToSemester = (sectionKey: string, toSemester: number): void => {
    updateSection(sectionKey, { semester: toSemester })
  }

  const moveEntry = (
    sectionKey: string,
    themeKey: string,
    entryKey: string,
    direction: -1 | 1,
  ): void => {
    updateTheme(sectionKey, themeKey, (theme) => {
      const index = theme.entries.findIndex((entry) => entry.key === entryKey)
      const current = index >= 0 ? theme.entries[index] : undefined
      if (!current) return theme
      // Занятия группируются по виду: двигаемся к соседнему занятию того же вида.
      let target = index + direction
      while (target >= 0 && target < theme.entries.length) {
        if (theme.entries[target]?.kind === current.kind) break
        target += direction
      }
      const neighbour =
        target >= 0 && target < theme.entries.length ? theme.entries[target] : undefined
      if (!neighbour || neighbour.kind !== current.kind) return theme
      const entries = [...theme.entries]
      entries[index] = neighbour
      entries[target] = current
      return { ...theme, entries }
    })
  }

  const toggleCompetency = (sectionKey: string, themeKey: string, code: string): void => {
    updateTheme(sectionKey, themeKey, (theme) => ({
      ...theme,
      competencyCodes: theme.competencyCodes.includes(code)
        ? theme.competencyCodes.filter((item) => item !== code)
        : [...theme.competencyCodes, code],
    }))
  }

  const distributeRemaining = (semester: number): void => {
    const unplaced: string[] = []
    const adds: Array<{
      sectionKey: string
      themeKey: string
      entryKey: string
      add: number
    }> = []
    let distributed = 0
    for (const kind of ADDABLE_KINDS) {
      const available = kindRemaining(semester, kind)
      if (available <= 0) continue
      const free: Array<{ sectionKey: string; themeKey: string; entryKey: string }> = []
      for (const section of ordered) {
        if (section.semester !== semester) continue
        for (const theme of section.themes) {
          for (const entry of theme.entries) {
            if (entry.kind === kind && entry.hours === 0) {
              free.push({ sectionKey: section.key, themeKey: theme.key, entryKey: entry.key })
            }
          }
        }
      }
      if (free.length === 0) {
        unplaced.push(`${KIND_SHORT_LABELS[kind]} — ${available} ч`)
        continue
      }
      const perEntry = Math.floor(available / free.length)
      let rest = available % free.length
      for (const target of free) {
        const add = perEntry + (rest > 0 ? 1 : 0)
        if (rest > 0) rest -= 1
        adds.push({ ...target, add })
      }
      distributed += available
    }
    if (distributed === 0) {
      if (unplaced.length > 0) {
        toast.error(`Нет свободных занятий для распределения: ${unplaced.join(', ')}`)
      } else {
        toast.error('Свободных часов для распределения нет')
      }
      return
    }
    persist(
      sections.map((section) => ({
        ...section,
        themes: section.themes.map((theme) => ({
          ...theme,
          entries: theme.entries.map((entry) => {
            const hit = adds.find(
              (item) =>
                item.sectionKey === section.key &&
                item.themeKey === theme.key &&
                item.entryKey === entry.key,
            )
            return hit ? { ...entry, hours: entry.hours + hit.add } : entry
          }),
        })),
      })),
    )
    if (unplaced.length > 0) {
      toast.info(`Не распределено: ${unplaced.join(', ')}`)
    }
  }

  const visibleSections = showAllSemesters
    ? ordered
    : ordered.filter((section) => section.semester === selectedSemester)

  const groups = useMemo(() => {
    const map = new Map<number, LocalSection[]>()
    for (const section of visibleSections) {
      const list = map.get(section.semester) ?? []
      list.push(section)
      map.set(section.semester, list)
    }
    const semesters = showAllSemesters ? semesterOptions : [selectedSemester]
    return semesters.map((semester) => ({ semester, sections: map.get(semester) ?? [] }))
  }, [visibleSections, showAllSemesters, semesterOptions, selectedSemester])

  const lastSemester = semesterOptions.at(-1)

  /** Строки одной темы: «Содержание», занятия и жирные разделители видов. */
  const renderTheme = (section: LocalSection, theme: LocalTheme): JSX.Element => {
    const themeNumber = numbering.themeNumber.get(theme.key) ?? ''
    const total = themeHours(theme)
    const entries = sortedEntries(theme.entries)
    const lectures = entries.filter((entry) => entry.kind === 'lecture')
    const practicals = entries.filter((entry) => entry.kind === 'practice' || entry.kind === 'lab')
    const selfStudies = entries.filter((entry) => entry.kind === 'self_study')
    const practicalHours = practicals.reduce((sum, entry) => sum + entry.hours, 0)
    const selfStudyHours = selfStudies.reduce((sum, entry) => sum + entry.hours, 0)
    const rowCount =
      1 + entries.length + (practicals.length > 0 ? 1 : 0) + (selfStudies.length > 0 ? 1 : 0)
    const canAddKind = kindAvailable(section.semester)
    const collapsed = collapsedThemes.has(theme.key)
    const unnamed = theme.title.trim().length === 0
    // Приёмник строки темы: занятия из других тем и целиком темы из других
    // разделов — наводиться точно на заголовок раздела не нужно.
    const acceptsEntries =
      dragging?.kind === 'entry' &&
      !(dragging.sectionKey === section.key && dragging.themeKey === theme.key)
    const acceptsThemes = dragging?.kind === 'theme' && dragging.sectionKey !== section.key
    const themeDropKey = `theme:${theme.key}`
    const themeDropActive = isDropActive(themeDropKey)
    const themeDropProps = {
      onDragOver: handleDragOver(themeDropKey, acceptsEntries || acceptsThemes),
      onDragLeave: (event: ReactDragEvent) => {
        const related = event.relatedTarget as Node | null
        if (related && event.currentTarget.contains(related)) return
        if (dropHint === themeDropKey) setDropHint(null)
      },
      onDrop: handleDrop(acceptsEntries || acceptsThemes, () => {
        if (dragging?.kind === 'entry') {
          moveEntryToTheme(
            dragging.sectionKey,
            dragging.themeKey,
            dragging.entryKey,
            section.key,
            theme.key,
          )
        } else if (dragging?.kind === 'theme') {
          moveThemeToSection(dragging.sectionKey, dragging.themeKey, section.key)
        }
      }),
      className: cn(themeDropActive && 'bg-primary/10 ring-2 ring-inset ring-primary/70'),
      'data-drop-active': themeDropActive ? 'true' : undefined,
    }

    const controlsCell = (
      <div className="space-y-1.5">
        <div className="flex items-start gap-2">
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="h-8 w-8 shrink-0"
            aria-label={collapsed ? 'Развернуть тему' : 'Свернуть тему'}
            title={collapsed ? 'Развернуть тему' : 'Свернуть тему'}
            onClick={() => toggleThemeCollapsed(theme.key)}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </Button>
          <div className="min-w-0 flex-1 space-y-0.5">
            <div className="flex items-center gap-2">
              <span
                draggable
                onDragStart={handleDragStart({
                  kind: 'theme',
                  sectionKey: section.key,
                  themeKey: theme.key,
                })}
                onDragEnd={handleDragEnd}
                className={cn(
                  'cursor-grab text-muted-foreground active:cursor-grabbing',
                  dragging?.kind === 'theme' && dragging.themeKey === theme.key && 'opacity-40',
                )}
                title="Перетащите тему в другой раздел (можно другого семестра)"
              >
                <GripVertical className="h-4 w-4" />
              </span>
              <span className="whitespace-nowrap font-semibold">Тема {themeNumber}</span>
            </div>
            <AutoGrowField
              value={theme.title}
              placeholder="Название темы"
              ariaLabel="Название темы"
              invalid={unnamed}
              onChange={(value) =>
                updateTheme(section.key, theme.key, (current) => ({
                  ...current,
                  title: value,
                }))
              }
            />
            {unnamed ? (
              <span className="block text-[10px] font-medium text-destructive">
                Не сохранится без названия
              </span>
            ) : null}
          </div>
        </div>
        <div className="flex items-center justify-between gap-1">
          <div className="flex items-center gap-1">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-8 w-8"
              aria-label="Тема выше"
              title="Переместить тему выше"
              onClick={() => moveTheme(section.key, theme.key, -1)}
            >
              <ArrowUp className="h-4 w-4" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-8 w-8"
              aria-label="Тема ниже"
              title="Переместить тему ниже"
              onClick={() => moveTheme(section.key, theme.key, 1)}
            >
              <ArrowDown className="h-4 w-4" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-8 w-8"
              aria-label="Удалить тему"
              title="Удалить тему со всеми занятиями"
              onClick={() => removeTheme(section.key, theme.key)}
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="h-8 w-8"
                aria-label="Добавить занятие"
                title={canAddKind ? 'Добавить занятие' : 'Нет свободных часов по видам занятий'}
                disabled={!canAddKind}
              >
                <Plus className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              {ADDABLE_KINDS.map((kind) => {
                const left = kindRemaining(section.semester, kind)
                const enabled = left > 0
                const defaultHours = left >= 2 ? 2 : 1
                return (
                  <DropdownMenuItem
                    key={kind}
                    disabled={!enabled}
                    title={
                      enabled
                        ? `Осталось ${left} ч, будет задано ${defaultHours} ч`
                        : 'Часы этого вида занятий уже распределены'
                    }
                    onSelect={() => addEntry(section.key, theme.key, kind, defaultHours)}
                  >
                    {KIND_LABELS[kind]}
                    {enabled ? ` — осталось ${left} ч` : ' — нет часов'}
                  </DropdownMenuItem>
                )
              })}
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    )

    const competencyCell = (
      <div className="flex flex-wrap gap-1">
        {detail.competencies.map((competency) => {
          const active = theme.competencyCodes.includes(competency.index)
          return (
            <button
              key={competency.id}
              type="button"
              aria-pressed={active}
              title={`${competency.index} — ${competency.name}. Нажмите, чтобы ${
                active ? 'убрать' : 'добавить'
              }`}
              onClick={() => toggleCompetency(section.key, theme.key, competency.index)}
              className={cn(
                badgeVariants({ variant: active ? 'default' : 'outline' }),
                'cursor-pointer hover:opacity-80',
              )}
            >
              {competency.index}
            </button>
          )
        })}
      </div>
    )

    const entryRow = (entry: LocalEntry): JSX.Element => {
      const label = numbering.entryLabel.get(entry.key) ?? ''
      const unnamed = entry.title.trim().length === 0
      return (
        <TableRow key={entry.key} {...themeDropProps}>
          <TableCell className="py-2 align-top">
            <div className="space-y-0.5">
              <div className="flex items-start gap-1">
                <span
                  draggable
                  onDragStart={handleDragStart({
                    kind: 'entry',
                    sectionKey: section.key,
                    themeKey: theme.key,
                    entryKey: entry.key,
                  })}
                  onDragEnd={handleDragEnd}
                  className={cn(
                    'mt-1 cursor-grab text-muted-foreground active:cursor-grabbing',
                    dragging?.kind === 'entry' && dragging.entryKey === entry.key && 'opacity-40',
                  )}
                  title="Перетащите занятие в другую тему"
                >
                  <GripVertical className="h-3.5 w-3.5" />
                </span>
                <AutoGrowField
                  value={entry.title}
                  placeholder="Название занятия"
                  ariaLabel={`Название занятия: ${label || 'занятие'}`}
                  invalid={unnamed}
                  onChange={(value) =>
                    updateEntry(section.key, theme.key, entry.key, {
                      title: value,
                    })
                  }
                />
              </div>
              <span className="block text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
                {label}
              </span>
              {unnamed ? (
                <span className="block text-[10px] font-medium text-destructive">
                  Не сохранится без названия
                </span>
              ) : null}
            </div>
          </TableCell>
          <TableCell className="py-2 align-top">
            <div className="flex items-center gap-1">
              <Input
                type="number"
                min={0}
                className="h-8 w-20"
                value={entry.hours === 0 ? '' : String(entry.hours)}
                aria-label={`Часы: ${label || 'занятие'}`}
                onChange={(event) => {
                  const parsed = Number.parseInt(event.target.value, 10)
                  updateEntry(section.key, theme.key, entry.key, {
                    hours: Number.isNaN(parsed) ? 0 : Math.max(0, parsed),
                  })
                }}
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="h-8 w-8"
                aria-label="Занятие выше"
                title="Переместить занятие выше"
                onClick={() => moveEntry(section.key, theme.key, entry.key, -1)}
              >
                <ArrowUp className="h-4 w-4" />
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="h-8 w-8"
                aria-label="Занятие ниже"
                title="Переместить занятие ниже"
                onClick={() => moveEntry(section.key, theme.key, entry.key, 1)}
              >
                <ArrowDown className="h-4 w-4" />
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="h-8 w-8"
                aria-label="Удалить занятие"
                title="Удалить занятие"
                onClick={() => removeEntry(section.key, theme.key, entry.key)}
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            </div>
          </TableCell>
        </TableRow>
      )
    }

    if (collapsed) {
      return (
        <TableRow key={theme.key} {...themeDropProps}>
          <TableCell className="align-top">{controlsCell}</TableCell>
          <TableCell className="bg-muted/40 font-bold text-xs">Содержание</TableCell>
          <TableCell className="bg-muted/40 font-bold text-xs">{total}</TableCell>
          <TableCell className="align-top">{competencyCell}</TableCell>
        </TableRow>
      )
    }

    return (
      <Fragment key={theme.key}>
        <TableRow {...themeDropProps}>
          <TableCell rowSpan={rowCount} className="align-top">
            {controlsCell}
          </TableCell>
          <TableCell className="bg-muted/40 font-bold text-xs">Содержание</TableCell>
          <TableCell className="bg-muted/40 font-bold text-xs">{total}</TableCell>
          <TableCell rowSpan={rowCount} className="align-top">
            {competencyCell}
          </TableCell>
        </TableRow>
        {lectures.map(entryRow)}
        {practicals.length > 0 ? (
          <Fragment key={`${theme.key}-practical`}>
            <TableRow>
              <TableCell className="bg-muted/40 font-bold text-xs">
                В том числе практических занятий и лабораторных работ
              </TableCell>
              <TableCell className="bg-muted/40 font-bold text-xs">{practicalHours}</TableCell>
            </TableRow>
            {practicals.map(entryRow)}
          </Fragment>
        ) : null}
        {selfStudies.length > 0 ? (
          <Fragment key={`${theme.key}-self-study`}>
            <TableRow>
              <TableCell className="bg-muted/40 font-bold text-xs">
                Самостоятельные работы
              </TableCell>
              <TableCell className="bg-muted/40 font-bold text-xs">{selfStudyHours}</TableCell>
            </TableRow>
            {selfStudies.map(entryRow)}
          </Fragment>
        ) : null}
      </Fragment>
    )
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="space-y-1">
            <Label>Семестр</Label>
            <Select
              value={String(selectedSemester)}
              onValueChange={(value) => setSelectedSemester(Number(value))}
              disabled={showAllSemesters}
            >
              <SelectTrigger className="w-44" aria-label="Семестр тематического плана">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {semesterOptions.map((semester) => {
                  const used = semesterTotals.get(semester) ?? 0
                  const limit = limits.get(semester)
                  return (
                    <SelectItem key={semester} value={String(semester)}>
                      Семестр {semester} ({used}
                      {limit !== undefined ? ` / ${limit}` : ''} ч)
                    </SelectItem>
                  )
                })}
              </SelectContent>
            </Select>
          </div>
          <div className="flex items-center gap-2 pb-2">
            <Switch
              id="all-semesters"
              checked={showAllSemesters}
              onCheckedChange={setShowAllSemesters}
            />
            <Label htmlFor="all-semesters">Все семестры на одной странице</Label>
          </div>
        </div>
        <p
          className="text-sm text-muted-foreground"
          title={`Всего по дисциплине ${requiredTotal} ч; ${remainingTotal} ч занимают курсовое проектирование, консультации и промежуточная аттестация`}
        >
          Задано по темам: {themesTotal} ч из {distributableTotal} ч
        </p>
      </div>

      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[26%]">Наименование разделов и тем</TableHead>
            <TableHead className="w-[34%]">
              Содержание и формы организации деятельности обучающихся
            </TableHead>
            <TableHead className="w-[22%]">
              Объем, акад. ч / в том числе в форме практической подготовки, акад. ч
            </TableHead>
            <TableHead className="w-[18%]">
              Коды компетенций, формированию которых способствует элемент программы
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {groups.map((group) => {
            const groupTotal = semesterTotals.get(group.semester) ?? 0
            const limit = limits.get(group.semester)
            const exceeded = limit !== undefined && groupTotal > limit
            const remainingParts = ADDABLE_KINDS.filter(
              (kind) => (kindComponents.get(group.semester)?.[kind] ?? 0) > 0,
            ).map((kind) => `${KIND_SHORT_LABELS[kind]} ${kindRemaining(group.semester, kind)} ч`)
            return (
              <Fragment key={`semester-${group.semester}`}>
                <TableRow
                  onDragOver={handleDragOver(
                    `semester:${group.semester}`,
                    dragging?.kind === 'section',
                  )}
                  onDragLeave={() => {
                    if (dropHint === `semester:${group.semester}`) setDropHint(null)
                  }}
                  onDrop={handleDrop(dragging?.kind === 'section', () => {
                    if (dragging?.kind !== 'section') return
                    moveSectionToSemester(dragging.sectionKey, group.semester)
                  })}
                  className={cn(
                    isDropActive(`semester:${group.semester}`) &&
                      'bg-primary/10 ring-2 ring-inset ring-primary/70',
                  )}
                >
                  <TableCell colSpan={4} className="bg-muted/60">
                    <div className="space-y-0.5">
                      <span className={`font-semibold ${exceeded ? 'text-destructive' : ''}`}>
                        Семестр {group.semester}: {groupTotal} ч
                        {limit !== undefined ? ` из ${limit} ч` : ''}
                      </span>
                      <p className="text-xs text-muted-foreground">
                        {remainingParts.length > 0
                          ? `Осталось распределить: ${remainingParts.join(' · ')}`
                          : 'Часы по видам занятий для семестра не заданы'}
                      </p>
                    </div>
                  </TableCell>
                </TableRow>
                {group.sections.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={4} className="text-center text-sm text-muted-foreground">
                      В семестре ещё нет разделов.
                    </TableCell>
                  </TableRow>
                ) : null}
                {group.sections.map((section) => {
                  const sectionNumber = numbering.sectionNumber.get(section.key) ?? 0
                  const sectionTotal = section.themes.reduce(
                    (sum, theme) => sum + themeHours(theme),
                    0,
                  )
                  const sectionCollapsed = collapsedSections.has(section.key)
                  const sectionUnnamed = section.title.trim().length === 0
                  const acceptsThemesForSection =
                    dragging?.kind === 'theme' && dragging.sectionKey !== section.key
                  return (
                    <Fragment key={section.key}>
                      <TableRow
                        onDragOver={handleDragOver(
                          `section:${section.key}`,
                          dragging?.kind === 'theme' && dragging.sectionKey !== section.key,
                        )}
                        onDragLeave={() => {
                          if (dropHint === `section:${section.key}`) setDropHint(null)
                        }}
                        onDrop={handleDrop(
                          dragging?.kind === 'theme' && dragging.sectionKey !== section.key,
                          () => {
                            if (dragging?.kind !== 'theme') return
                            moveThemeToSection(dragging.sectionKey, dragging.themeKey, section.key)
                          },
                        )}
                        className={cn(
                          isDropActive(`section:${section.key}`) &&
                            'bg-primary/10 ring-2 ring-inset ring-primary/70',
                        )}
                      >
                        <TableCell colSpan={2} className="bg-background">
                          <div className="flex flex-wrap items-start gap-2">
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon"
                              className="h-8 w-8 shrink-0"
                              aria-label={
                                sectionCollapsed ? 'Развернуть раздел' : 'Свернуть раздел'
                              }
                              title={sectionCollapsed ? 'Развернуть раздел' : 'Свернуть раздел'}
                              onClick={() => toggleSectionCollapsed(section.key)}
                            >
                              {sectionCollapsed ? (
                                <ChevronRight className="h-4 w-4" />
                              ) : (
                                <ChevronDown className="h-4 w-4" />
                              )}
                            </Button>
                            <span
                              draggable
                              onDragStart={handleDragStart({
                                kind: 'section',
                                sectionKey: section.key,
                              })}
                              onDragEnd={handleDragEnd}
                              className={cn(
                                'mt-1.5 cursor-grab text-muted-foreground active:cursor-grabbing',
                                dragging?.kind === 'section' &&
                                  dragging.sectionKey === section.key &&
                                  'opacity-40',
                              )}
                              title="Перетащите раздел в другой семестр"
                            >
                              <GripVertical className="h-4 w-4" />
                            </span>
                            <span className="pt-1.5 font-semibold">Раздел {sectionNumber}.</span>
                            <div className="min-w-40 flex-1 space-y-0.5">
                              <AutoGrowField
                                value={section.title}
                                placeholder="Название раздела"
                                ariaLabel="Название раздела"
                                invalid={sectionUnnamed}
                                onChange={(value) => updateSection(section.key, { title: value })}
                              />
                              {sectionUnnamed ? (
                                <span className="block text-[10px] font-medium text-destructive">
                                  Не сохранится без названия
                                </span>
                              ) : null}
                            </div>
                          </div>
                        </TableCell>
                        <TableCell className="font-semibold">{sectionTotal}</TableCell>
                        <TableCell className="align-top">
                          <div className="flex items-center justify-end gap-1">
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon"
                              aria-label="Раздел выше"
                              title="Переместить раздел выше"
                              onClick={() => moveSection(section.key, -1)}
                            >
                              <ArrowUp className="h-4 w-4" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon"
                              aria-label="Раздел ниже"
                              title="Переместить раздел ниже"
                              onClick={() => moveSection(section.key, 1)}
                            >
                              <ArrowDown className="h-4 w-4" />
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon"
                              aria-label="Удалить раздел"
                              title="Удалить раздел со всеми темами"
                              onClick={() => removeSection(section.key)}
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                      {sectionCollapsed ? null : (
                        <>
                          {section.themes.map((theme) => renderTheme(section, theme))}
                          <TableRow
                            onDragOver={handleDragOver(
                              `add-theme:${section.key}`,
                              acceptsThemesForSection,
                            )}
                            onDragLeave={() => {
                              if (dropHint === `add-theme:${section.key}`) setDropHint(null)
                            }}
                            onDrop={handleDrop(acceptsThemesForSection, () => {
                              if (dragging?.kind !== 'theme') return
                              moveThemeToSection(
                                dragging.sectionKey,
                                dragging.themeKey,
                                section.key,
                              )
                            })}
                            className={cn(
                              isDropActive(`add-theme:${section.key}`) &&
                                'bg-primary/10 ring-2 ring-inset ring-primary/70',
                            )}
                          >
                            <TableCell colSpan={3} />
                            <TableCell className="py-2 text-right">
                              <div className="flex items-center justify-end gap-2">
                                <span className="text-sm text-muted-foreground">Добавить тему</span>
                                <Button
                                  type="button"
                                  variant="ghost"
                                  size="icon"
                                  className="h-8 w-8"
                                  aria-label="Добавить тему"
                                  title="Добавить тему в раздел"
                                  onClick={() => addTheme(section.key)}
                                >
                                  <Plus className="h-4 w-4" />
                                </Button>
                              </div>
                            </TableCell>
                          </TableRow>
                        </>
                      )}
                    </Fragment>
                  )
                })}
                <TableRow>
                  <TableCell colSpan={3} />
                  <TableCell className="py-2 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <span className="text-sm text-muted-foreground">Добавить раздел</span>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8"
                        aria-label="Добавить раздел"
                        title="Добавить раздел в семестр"
                        onClick={() => addSection(group.semester)}
                      >
                        <Plus className="h-4 w-4" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              </Fragment>
            )
          })}
          {showAllSemesters || selectedSemester === lastSemester ? (
            <>
              {remainingRows.map((row) => (
                <TableRow key={row.key}>
                  <TableCell colSpan={2} className="font-semibold">
                    {row.label}
                    {(row.moved_from?.length ?? 0) > 0 ? (
                      <span
                        className="cursor-help align-super text-[10px] font-bold text-muted-foreground"
                        title={`Часы перенесены из ${(row.moved_from ?? []).join(', ')} в счет дифференцированного зачета`}
                      >
                        {' '}
                        *
                      </span>
                    ) : null}
                  </TableCell>
                  <TableCell className="font-semibold">{row.hours}</TableCell>
                  <TableCell />
                </TableRow>
              ))}
            </>
          ) : null}
          <TableRow>
            <TableCell colSpan={2} className="font-bold">
              Всего по тематическому плану
            </TableCell>
            <TableCell className="font-bold">{specifiedTotal}</TableCell>
            <TableCell />
          </TableRow>
        </TableBody>
      </Table>

      {movedSources.length > 0 ? (
        <p className="text-xs text-muted-foreground">
          <span className="font-semibold" aria-hidden="true">
            *
          </span>{' '}
          Часы перенесены из {movedSources.join(', ')} в счет дифференцированного зачета (когда часы
          аттестации не указаны в учебном плане).
        </p>
      ) : null}

      {groups.some((group) => group.sections.length > 0) ? (
        <div className="flex flex-wrap gap-2">
          {groups
            .filter((group) => group.sections.length > 0)
            .map((group) => {
              const canDistribute = kindAvailable(group.semester)
              return (
                <Button
                  key={group.semester}
                  type="button"
                  variant="secondary"
                  size="sm"
                  disabled={!canDistribute}
                  title={
                    canDistribute
                      ? 'Разложить оставшиеся часы по свободным занятиям семестра'
                      : 'Нет часов для распределения'
                  }
                  onClick={() => distributeRemaining(group.semester)}
                >
                  <Sparkles className="h-4 w-4" />
                  Распределить оставшиеся часы
                  {groups.length > 1 ? ` — семестр ${group.semester}` : ''}
                </Button>
              )
            })}
        </div>
      ) : null}

      <div className="flex flex-wrap items-stretch gap-4">
        {errors.length > 0 ? (
          <div
            role="alert"
            className="min-w-72 flex-1 rounded-md border border-destructive bg-destructive/10 p-4 text-sm text-destructive"
          >
            <p className="mb-1 font-semibold">Исправьте ошибки этапа:</p>
            <ul className="list-inside list-disc space-y-0.5">
              {errors.map((error) => (
                <li key={error}>{error}</li>
              ))}
            </ul>
          </div>
        ) : null}
        <div
          className={`min-w-72 flex-1 rounded-md border p-4 text-sm ${
            difference === 0
              ? 'border-emerald-500 text-emerald-700'
              : 'border-destructive text-destructive'
          }`}
        >
          <p className="font-semibold">
            Всего задано: {specifiedTotal} ч из {requiredTotal} ч
          </p>
          {difference === 0 ? (
            <p>Часы совпадают — рабочую программу можно формировать.</p>
          ) : difference > 0 ? (
            <p>
              Не хватает {difference} ч. Формирование рабочей программы заблокировано, пока часы не
              совпадут с объёмом дисциплины.
            </p>
          ) : (
            <p>
              Лишние {-difference} ч. Формирование рабочей программы заблокировано, пока часы не
              совпадут с объёмом дисциплины.
            </p>
          )}
          <p className="mt-1 text-xs text-muted-foreground">
            Сумма включает часы тем и оставшиеся виды работ: курсовое проектирование, консультации и
            промежуточную аттестацию.
          </p>
        </div>
      </div>
    </div>
  )
}
