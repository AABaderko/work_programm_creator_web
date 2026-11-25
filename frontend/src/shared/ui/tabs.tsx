import { useState } from 'react'
import type { ReactNode } from 'react'
import { cn } from '@/shared/lib/utils'

export interface TabItem {
  id: string
  label: string
  content: ReactNode
}

interface TabsProps {
  tabs: TabItem[]
  defaultId?: string
}

/** Простые вкладки: только активная вкладка монтирует своё содержимое. */
export function Tabs({ tabs, defaultId }: TabsProps): JSX.Element {
  const [activeId, setActiveId] = useState(defaultId ?? tabs[0]?.id ?? '')
  const active = tabs.find((tab) => tab.id === activeId) ?? tabs[0]
  if (!active) return <div />

  return (
    <div className="space-y-4">
      <div
        role="tablist"
        aria-label="Таблицы учебного плана"
        className="flex flex-wrap gap-1 border-b"
      >
        {tabs.map((tab) => (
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
      <div role="tabpanel" id={`panel-${active.id}`} aria-labelledby={`tab-${active.id}`}>
        {active.content}
      </div>
    </div>
  )
}
