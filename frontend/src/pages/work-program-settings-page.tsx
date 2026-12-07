import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { PracticalSettingsForm } from '@/features/workProgram/practical-settings-form'
import { Button } from '@/shared/ui/button'

/** Страница настроек практической подготовки. */
export default function WorkProgramSettingsPage(): JSX.Element {
  return (
    <div className="space-y-6">
      <div>
        <Button variant="ghost" size="sm" asChild className="mb-2 -ml-2">
          <Link to="/work-programs">
            <ArrowLeft className="h-4 w-4" />К списку программ
          </Link>
        </Button>
        <h1 className="text-3xl font-bold tracking-tight">Настройки рабочих программ</h1>
        <p className="mt-1 text-muted-foreground">
          Правила расчёта практической подготовки для новых программ.
        </p>
      </div>
      <PracticalSettingsForm />
    </div>
  )
}
