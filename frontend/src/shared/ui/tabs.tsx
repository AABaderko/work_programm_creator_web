import { useState } from 'react'
import type { ReactNode } from 'react'
import { cn } from '@/shared/lib/utils'

export interface TabItem {
  id: string
  label: string
  content: ReactNode
  /** Вкладки одной группы собираются в отдельный ряд. */
  group?: string
}

interface TabsProps {
  tabs: TabItem[]
  defaultId?: string
  ariaLabel?: string
}

interface TabGroup {
  id: string
  tabs: TabItem[]
}

function collectGroups(tabs: TabItem[]): TabGroup[] {
  const groups: TabGroup[] = []
  const byId = new Map<string, TabGroup>()
  for (const tab of tabs) {
    const id = tab.group ?? 'ungrouped'
    let group = byId.get(id)
    if (!group) {
      group = { id, tabs: [] }
      byId.set(id, group)
      groups.push(group)
    }
    group.tabs.push(tab)
  }
  return groups
}

/** Простые вкладки: только активная вкладка монтирует своё содержимое. */
export function Tabs({ tabs, defaultId, ariaLabel }: TabsProps): JSX.Element {
  const [activeId, setActiveId] = useState(defaultId ?? tabs[0]?.id ?? '')
  const active = tabs.find((tab) => tab.id === activeId) ?? tabs[0]
  if (!active) return <div />

  const groups = collectGroups(tabs)

  return (
    <div className="space-y-4">
      <div role="tablist" aria-label={ariaLabel ?? 'Вкладки'} className="flex flex-col border-b">
        {groups.map((group, index) => (
          <div
            key={group.id}
            role="presentation"
            data-group={group.id}
            className={cn(
              'flex flex-wrap gap-1',
              index > 0 && 'pt-2',
              index < groups.length - 1 && 'border-b',
            )}
          >
            {group.tabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                id={`tab-${tab.id}`}
                aria-selected={tab.id === active.id}
                aria-controls={`panel-${tab.id}`}
                className={cn(
                  '-mb-px rounded-t-md border-b-2 px-3 py-2 text-sm font-medium transition-colors',
                  tab.id === active.id
                    ? 'border-primary text-foreground'
                    : 'border-transparent text-muted-foreground hover:text-foreground',
                )}
                onClick={() => setActiveId(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </div>
        ))}
      </div>
      <div role="tabpanel" id={`panel-${active.id}`} aria-labelledby={`tab-${active.id}`}>
        {active.content}
      </div>
    </div>
  )
}
