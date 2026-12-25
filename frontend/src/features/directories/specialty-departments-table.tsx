import { useState } from 'react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import type { Department } from '@/entities/department/types'
import { useAssignSpecialtyDepartmentMutation } from '@/entities/specialtyDepartment/hooks'
import type { SpecialtyDepartment } from '@/entities/specialtyDepartment/types'
import { Combobox } from '@/shared/ui/combobox'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'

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
        payload: { department_id: value === '' ? null : value },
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
              <div className="w-72">
                <Combobox
                  ariaLabel={`Отделение для ${specialty.spec_code}`}
                  value={specialty.department_id ?? null}
                  onChangeValue={(value) => void handleChange(specialty.id, value)}
                  options={departments.map((department) => ({
                    value: department.id,
                    label: department.code,
                    hint: department.name,
                  }))}
                  noneLabel="Не задано"
                  placeholder="Не задано"
                  disabled={!canManage || pendingId === specialty.id}
                />
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
