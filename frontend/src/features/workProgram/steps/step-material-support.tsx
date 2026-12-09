import { useEffect, useMemo, useState } from 'react'
import { useAuditoriumGroupsQuery, useAuditoriumsQuery } from '@/entities/auditorium/hooks'
import type { Auditorium } from '@/entities/auditorium/types'
import { Spinner } from '@/shared/ui/spinner'
import type { WorkProgramStepProps } from './types'

const ERROR_MESSAGE = 'Выберите хотя бы одну аудиторию из учебного плана'

/** Этап 6: выбор аудиторий учебного плана для материально-технического обеспечения. */
export function StepMaterialSupport({
  detail,
  save,
  reportErrors,
}: WorkProgramStepProps): JSX.Element {
  const groupsQuery = useAuditoriumGroupsQuery(detail.plan_id)
  const auditoriumsQuery = useAuditoriumsQuery(detail.plan_id)
  // Локальный выбор — источник истины после монтирования, как в EditableTextList.
  const [selected, setSelected] = useState<string[]>(detail.auditorium_ids)

  useEffect(() => {
    reportErrors(selected.length > 0 ? [] : [ERROR_MESSAGE])
  }, [selected, reportErrors])

  const groups = groupsQuery.data?.items ?? []
  const auditoriums = useMemo(() => auditoriumsQuery.data?.items ?? [], [auditoriumsQuery.data])

  const auditoriumsByGroup = useMemo(() => {
    const map = new Map<string, Auditorium[]>()
    for (const auditorium of auditoriums) {
      const key = auditorium.group_id ?? ''
      const list = map.get(key) ?? []
      list.push(auditorium)
      map.set(key, list)
    }
    return map
  }, [auditoriums])

  const ungrouped = auditoriumsByGroup.get('') ?? []

  const toggle = (auditoriumId: string, checked: boolean): void => {
    const next = checked
      ? [...selected.filter((item) => item !== auditoriumId), auditoriumId]
      : selected.filter((item) => item !== auditoriumId)
    setSelected(next)
    save({ auditorium_ids: next })
  }

  if (groupsQuery.isPending || auditoriumsQuery.isPending) {
    return <Spinner label="Загрузка аудиторий..." />
  }

  const renderAuditoriums = (items: Auditorium[]): JSX.Element => (
    <div className="grid gap-2 sm:grid-cols-2">
      {items.map((auditorium) => (
        <label
          key={auditorium.id}
          className="flex cursor-pointer items-center gap-3 rounded-md border px-4 py-3 text-sm"
        >
          <input
            type="checkbox"
            checked={selected.includes(auditorium.id)}
            onChange={(event) => toggle(auditorium.id, event.target.checked)}
          />
          {auditorium.name}
        </label>
      ))}
    </div>
  )

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Выберите аудитории из учебного плана, необходимые для реализации программы. В DOCX каждая
        группа аудиторий будет начинаться с нового абзаца, а аудитории — перечисляться в одной
        строке.
      </p>
      {groups.length === 0 && ungrouped.length === 0 ? (
        <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
          В учебном плане нет аудиторий. Добавьте их в разделе «Аудитории» учебного плана.
        </div>
      ) : null}
      {groups.map((group) => {
        const items = auditoriumsByGroup.get(group.id) ?? []
        if (items.length === 0) return null
        return (
          <section key={group.id} className="rounded-md border">
            <h3 className="border-b bg-muted/50 px-4 py-2 text-sm font-semibold">{group.name}</h3>
            <div className="p-4">{renderAuditoriums(items)}</div>
          </section>
        )
      })}
      {ungrouped.length > 0 ? (
        <section className="rounded-md border">
          <h3 className="border-b bg-muted/50 px-4 py-2 text-sm font-semibold">Без группы</h3>
          <div className="p-4">{renderAuditoriums(ungrouped)}</div>
        </section>
      ) : null}
    </div>
  )
}
