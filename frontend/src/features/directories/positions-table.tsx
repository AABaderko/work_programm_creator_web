import { Lock } from 'lucide-react'
import { useDeletePositionMutation } from '@/entities/position/hooks'
import type { Position } from '@/entities/position/types'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { EditPositionDialog } from '@/features/directories/edit-position-dialog'

interface PositionsTableProps {
  positions: Position[]
  canManage: boolean
}

export function PositionsTable({ positions, canManage }: PositionsTableProps): JSX.Element {
  const deleteMutation = useDeletePositionMutation()

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Код</TableHead>
          <TableHead>Наименование</TableHead>
          <TableHead>Тип</TableHead>
          {canManage ? <TableHead className="text-right">Действия</TableHead> : null}
        </TableRow>
      </TableHeader>
      <TableBody>
        {positions.map((position) => (
          <TableRow key={position.id}>
            <TableCell className="font-medium">{position.code}</TableCell>
            <TableCell>{position.name}</TableCell>
            <TableCell>
              <Badge variant={position.is_system ? 'secondary' : 'outline'}>
                {position.is_system ? 'Системная' : 'Пользовательская'}
              </Badge>
            </TableCell>
            {canManage ? (
              <TableCell>
                <div className="flex justify-end gap-1">
                  <EditPositionDialog position={position} />
                  {position.is_system ? (
                    <Button
                      variant="ghost"
                      size="icon"
                      disabled
                      aria-label={`Системную запись ${position.code} нельзя удалить`}
                      title="Системную запись нельзя удалить"
                    >
                      <Lock className="h-4 w-4 text-muted-foreground" />
                    </Button>
                  ) : (
                    <DeleteDirectoryDialog
                      entityLabel="должность"
                      name={position.name}
                      successMessage="Должность удалена"
                      errorMessage="Не удалось удалить должность"
                      isPending={deleteMutation.isPending}
                      ariaLabel={`Удалить ${position.code}`}
                      onConfirm={async () => {
                        await deleteMutation.mutateAsync(position.id)
                      }}
                    />
                  )}
                </div>
              </TableCell>
            ) : null}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
