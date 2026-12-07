import { useState } from 'react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import type { Department } from '@/entities/department/types'
import { useAssignSpecialtyDepartmentMutation } from '@/entities/specialtyDepartment/hooks'
import type { SpecialtyDepartment } from '@/entities/specialtyDepartment/types'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'

/** Radix Select не допускает пустую строку в качестве значения. */
const NONE_VALUE = '__none__'

interface SpecialtyDepartmentsTableProps {
  specialties: SpecialtyDepartment[]
  departments: Department[]
  canManage: boolean
}

export function SpecialtyDepartmentsTable({
  specialties,
  departments,
  canManage,
}: SpecialtyDepartmentsTableProps): JSX.Element {
  const assignMutation = useAssignSpecialtyDepartmentMutation()
  const [pendingId, setPendingId] = useState<string | null>(null)

  const handleChange = async (id: string, value: string): Promise<void> => {
    setPendingId(id)
    try {
      await assignMutation.mutateAsync({
        id,
        payload: { department_id: value === NONE_VALUE ? null : value },
      })
      toast.success('Отделение обновлено')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось назначить отделение'))
    } finally {
      setPendingId(null)
    }
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Код профессии / специальности</TableHead>
          <TableHead>Наименование</TableHead>
          <TableHead>Отделение</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {specialties.map((specialty) => (
          <TableRow key={specialty.id}>
            <TableCell className="font-medium">{specialty.spec_code}</TableCell>
            <TableCell>{specialty.spec_name ?? '—'}</TableCell>
            <TableCell>
              <Select
                value={specialty.department_id ?? NONE_VALUE}
                onValueChange={(value) => void handleChange(specialty.id, value)}
                disabled={!canManage || pendingId === specialty.id}
              >
                <SelectTrigger className="w-72" aria-label={`Отделение для ${specialty.spec_code}`}>
                  <SelectValue placeholder="Не задано" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE_VALUE}>Не задано</SelectItem>
                  {departments.map((department) => (
                    <SelectItem key={department.id} value={department.id}>
                      {department.code}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
