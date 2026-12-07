import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { WorkProgramCreateForm } from '@/features/workProgram/work-program-create-form'
import { Button } from '@/shared/ui/button'

/** Страница выбора учебного плана и дисциплины для новой рабочей программы. */
export default function WorkProgramCreatePage(): JSX.Element {
  return (
    <div className="space-y-6">
      <div>
        <Button variant="ghost" size="sm" asChild className="mb-2 -ml-2">
          <Link to="/work-programs">
            <ArrowLeft className="h-4 w-4" />К списку программ
          </Link>
        </Button>
        <h1 className="text-3xl font-bold tracking-tight">Создание рабочей программы</h1>
        <p className="mt-1 text-muted-foreground">
          Сначала выберите учебный план и дисциплину, затем заполните этапы.
        </p>
      </div>
      <WorkProgramCreateForm />
    </div>
  )
}
