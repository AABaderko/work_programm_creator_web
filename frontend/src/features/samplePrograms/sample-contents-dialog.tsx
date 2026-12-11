import { useState } from 'react'
import { Loader2 } from 'lucide-react'
import type { SampleContentFull, SampleProgram } from '@/entities/workProgram/types'
import { formatDate } from '@/shared/lib/date'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/shared/ui/dialog'
import { SampleStatusBadge } from './sample-status-badge'
import { Spinner } from '@/shared/ui/spinner'
import { useSampleContentQuery } from '@/entities/workProgram/hooks'
interface SampleContentsDialogProps {
  sample: SampleProgram | null
  initialContentId: string | null
  onOpenChange: (open: boolean) => void
}
const ENTRY_KIND_LABELS: Record<string, string> = {
  lecture: 'Лекция',
  practice: 'Практика',
  lab: 'Лабораторная',
  self_study: 'Самост. работа',
}
const EDITION_KIND_LABELS: Record<string, string> = {
  book: 'Книга',
  article: 'Статья',
  electronic: 'Электронный ресурс',
  normative: 'Нормативный документ',
}
const ASSESSMENT_SECTION_LABELS: Record<string, string> = {
  skills: 'Умения',
  knowledge: 'Знания',
}
const ASSESSMENT_COLUMN_LABELS: Record<string, string> = {
  result: 'Результаты обучения',
  criteria: 'Критерии оценки',
  method: 'Методы оценки',
}
/** Просмотр содержимого, извлечённого ИИ из файла примерных программ. */
export function SampleContentsDialog({
  sample,
  initialContentId,
  onOpenChange,
}: SampleContentsDialogProps): JSX.Element {
  const [contentId, setContentId] = useState<string | null>(initialContentId)
  const contentQuery = useSampleContentQuery(contentId ?? '', contentId !== null && !!sample)
  const content: SampleContentFull | undefined = contentQuery.data
  return (
    <Dialog
      open={sample !== null}
      onOpenChange={(open) => {
        if (!open) {
          setContentId(initialContentId)
          onOpenChange(false)
        }
      }}
    >
      <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Извлечённое ИИ содержимое</DialogTitle>
          <DialogDescription>
            {sample?.file_name ?? 'Файл'} · загружено {sample ? formatDate(sample.created_at) : '—'}
          </DialogDescription>
        </DialogHeader>
        {sample && sample.contents.length > 1 ? (
          <div className="flex flex-wrap gap-2">
            {sample.contents.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setContentId(item.id)}
                className={`rounded-md border px-2 py-1 text-left text-xs transition-colors ${
                  contentId === item.id
                    ? 'border-primary bg-primary/5 font-medium'
                    : 'hover:bg-accent'
                }`}
              >
                {item.discipline_code ? `${item.discipline_code} · ` : ''}
                {item.discipline_name}
              </button>
            ))}
          </div>
        ) : null}
        {content ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="font-medium">
                {content.discipline_code ? `${content.discipline_code} · ` : ''}
                {content.discipline_name}
              </span>
              {content.spec_code ? (
                <span className="text-muted-foreground">Специальность {content.spec_code}</span>
              ) : null}
              <SampleStatusBadge status={content.status} />
            </div>
            {content.data.sections.length > 0 ? (
              <div className="space-y-2">
                <h4 className="text-sm font-semibold">Разделы и темы</h4>
                <div className="space-y-2">
                  {content.data.sections.map((section, sectionIndex) => (
                    <div key={sectionIndex} className="rounded-md border p-3">
                      <p className="text-sm font-medium">
                        Семестр {section.semester}
                        {section.title ? ` · ${section.title}` : ''}
                      </p>
                      <ul className="mt-1 space-y-1">
                        {section.themes.map((theme, themeIndex) => (
                          <li key={themeIndex} className="text-sm">
                            <span className="font-medium">{theme.title}</span>
                            {theme.total_hours > 0 ? (
                              <span className="text-muted-foreground">
                                {' '}
                                — {theme.total_hours} ч
                              </span>
                            ) : null}
                            {theme.entries.length > 0 ? (
                              <ul className="ml-4 list-disc text-xs text-muted-foreground">
                                {theme.entries.map((entry, entryIndex) => (
                                  <li key={entryIndex}>
                                    {ENTRY_KIND_LABELS[entry.kind] ?? entry.kind}
                                    {entry.title ? `: ${entry.title}` : ''} — {entry.hours} ч
                                  </li>
                                ))}
                              </ul>
                            ) : null}
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
            {content.data.competencies.length > 0 ? (
              <div className="space-y-2">
                <h4 className="text-sm font-semibold">Компетенции: умения и знания</h4>
                <div className="space-y-1">
                  {content.data.competencies.map((group) => (
                    <div key={group.code} className="space-y-2 rounded-md border p-3 text-sm">
                      <p className="font-medium">{group.code}</p>
                      {group.skills.length > 0 ? (
                        <div>
                          <p className="text-xs font-semibold uppercase text-muted-foreground">
                            Умения
                          </p>
                          <ul className="ml-4 list-disc">
                            {group.skills.map((skill, index) => (
                              <li key={index}>{skill}</li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                      {group.knowledge.length > 0 ? (
                        <div>
                          <p className="text-xs font-semibold uppercase text-muted-foreground">
                            Знания
                          </p>
                          <ul className="ml-4 list-disc">
                            {group.knowledge.map((item, index) => (
                              <li key={index}>{item}</li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
            {content.data.assessment_rows.length > 0 ? (
              <div className="space-y-2">
                <h4 className="text-sm font-semibold">Контроль и оценка</h4>
                <ul className="space-y-1 text-sm">
                  {content.data.assessment_rows.map((row, index) => (
                    <li key={index} className="rounded-md border p-2">
                      <span className="font-medium">
                        {ASSESSMENT_SECTION_LABELS[row.section] ?? row.section} ·{' '}
                        {ASSESSMENT_COLUMN_LABELS[row.column] ?? row.column}
                      </span>
                      : {row.text}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            {content.data.editions.length > 0 ? (
              <div className="space-y-2">
                <h4 className="text-sm font-semibold">Издания</h4>
                <ul className="space-y-1 text-sm">
                  {content.data.editions.map((edition, index) => (
                    <li key={index} className="rounded-md border p-2">
                      <span className="font-medium">
                        {EDITION_KIND_LABELS[edition.kind] ?? edition.kind}
                      </span>
                      : {edition.title}
                      {edition.authors ? `, ${edition.authors}` : ''}
                      {edition.year ? ` (${edition.year})` : ''}
                      {edition.url ? ` — ${edition.url}` : ''}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        ) : contentId !== null ? (
          <Spinner label="Загружаем содержимое..." />
        ) : (
          <p className="text-sm text-muted-foreground">Выберите программу из файла.</p>
        )}
        {contentQuery.isFetching && !content ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
      </DialogContent>
    </Dialog>
  )
}
