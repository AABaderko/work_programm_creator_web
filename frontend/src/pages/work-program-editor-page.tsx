import { Link, useParams } from 'react-router-dom'
import { useWorkProgramQuery } from '@/entities/workProgram/hooks'
import { WorkProgramEditor } from '@/features/workProgram/work-program-editor'
import { Button } from '@/shared/ui/button'
import { Spinner } from '@/shared/ui/spinner'

/** Страница пошагового редактирования рабочей программы. */
export default function WorkProgramEditorPage(): JSX.Element {
  const { workProgramId } = useParams<{ workProgramId: string }>()
  const query = useWorkProgramQuery(workProgramId ?? '', Boolean(workProgramId))

  if (query.isPending) {
    return <Spinner label="Загружаем рабочую программу..." />
  }
  if (query.isError || !query.data) {
    return (
      <div className="space-y-4">
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          Не удалось загрузить рабочую программу
        </div>
        <Button variant="outline" asChild>
          <Link to="/work-programs">К списку программ</Link>
        </Button>
      </div>
    )
  }
  return <WorkProgramEditor detail={query.data} />
}
