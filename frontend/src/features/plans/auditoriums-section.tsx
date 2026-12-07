import { Fragment, useMemo } from 'react'
import {
  useAuditoriumGroupsQuery,
  useAuditoriumsQuery,
  useCreateAuditoriumGroupMutation,
  useCreateAuditoriumMutation,
  useDeleteAuditoriumGroupMutation,
  useDeleteAuditoriumMutation,
  useUpdateAuditoriumGroupMutation,
  useUpdateAuditoriumMutation,
} from '@/entities/auditorium/hooks'
import type { Auditorium, AuditoriumGroup } from '@/entities/auditorium/types'
import type { AuditoriumFormValues, AuditoriumGroupFormValues } from '@/entities/auditorium/schema'
import { AuditoriumDialog } from '@/features/plans/auditorium-dialog'
import { AuditoriumGroupDialog } from '@/features/plans/auditorium-group-dialog'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
interface AuditoriumsSectionProps {
  planId: string
  canManage: boolean
}
/** Таблица «Аудитории»: группы плана и относящиеся к ним аудитории. */
export function AuditoriumsSection({ planId, canManage }: AuditoriumsSectionProps): JSX.Element {
  const groupsQuery = useAuditoriumGroupsQuery(planId)
  const auditoriumsQuery = useAuditoriumsQuery(planId)
  const createGroupMutation = useCreateAuditoriumGroupMutation()
  const updateGroupMutation = useUpdateAuditoriumGroupMutation()
  const deleteGroupMutation = useDeleteAuditoriumGroupMutation()
  const createAuditoriumMutation = useCreateAuditoriumMutation()
  const updateAuditoriumMutation = useUpdateAuditoriumMutation()
  const deleteAuditoriumMutation = useDeleteAuditoriumMutation()
  const isPending =
    groupsQuery.isPending ||
    auditoriumsQuery.isPending ||
    createGroupMutation.isPending ||
    updateGroupMutation.isPending ||
    deleteGroupMutation.isPending ||
    createAuditoriumMutation.isPending ||
    updateAuditoriumMutation.isPending ||
    deleteAuditoriumMutation.isPending
  const groups = groupsQuery.data?.items ?? []
  const auditoriumsByGroup = useMemo(() => {
    const items = auditoriumsQuery.data?.items ?? []
    const map = new Map<string, Auditorium[]>()
    for (const auditorium of items) {
      const key = auditorium.group_id ?? ''
      const list = map.get(key) ?? []
      list.push(auditorium)
      map.set(key, list)
    }
    return map
  }, [auditoriumsQuery.data])
  const ungrouped = auditoriumsByGroup.get('') ?? []
  const handleCreateGroup = async (values: AuditoriumGroupFormValues): Promise<void> => {
    await createGroupMutation.mutateAsync({ plan_id: planId, name: values.name })
  }
  const handleUpdateGroup = async (
    values: AuditoriumGroupFormValues,
    groupId?: string,
  ): Promise<void> => {
    if (!groupId) return
    await updateGroupMutation.mutateAsync({ id: groupId, payload: { name: values.name } })
  }
  const handleCreateAuditorium = async (
    values: AuditoriumFormValues,
    auditoriumId?: string,
  ): Promise<void> => {
    if (auditoriumId) {
      await updateAuditoriumMutation.mutateAsync({
        id: auditoriumId,
        payload: { group_id: values.group_id, name: values.name },
      })
      return
    }
    await createAuditoriumMutation.mutateAsync({
      plan_id: planId,
      group_id: values.group_id,
      name: values.name,
    })
  }
  const renderGroupAuditoriums = (groupId: string): JSX.Element | null => {
    const items = auditoriumsByGroup.get(groupId) ?? []
    if (items.length === 0) return null
    return (
      <>
        {items.map((auditorium) => (
          <TableRow key={auditorium.id}>
            <TableCell className="pl-10">{auditorium.name}</TableCell>
            <TableCell className="w-24">
              {canManage ? (
                <div className="flex justify-end gap-1">
                  <AuditoriumDialog
                    planId={planId}
                    groups={groups}
                    isPending={isPending}
                    auditorium={auditorium}
                    onSubmit={handleCreateAuditorium}
                  />
                  <DeleteDirectoryDialog
                    entityLabel="аудиторию"
                    name={auditorium.name}
                    successMessage="Аудитория удалена"
                    errorMessage="Не удалось удалить аудиторию"
                    isPending={isPending}
                    ariaLabel={`Удалить аудиторию ${auditorium.name}`}
                    onConfirm={async () => {
                      await deleteAuditoriumMutation.mutateAsync(auditorium.id)
                    }}
                  />
                </div>
              ) : null}
            </TableCell>
          </TableRow>
        ))}
      </>
    )
  }
  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <CardTitle className="text-xl">Аудитории</CardTitle>
            <CardDescription>Группы аудиторий плана и относящиеся к ним аудитории</CardDescription>
          </div>
          {canManage ? (
            <AuditoriumGroupDialog isPending={isPending} onSubmit={handleCreateGroup} />
          ) : null}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {groupsQuery.isPending || auditoriumsQuery.isPending ? (
          <Spinner label="Загружаем аудитории..." />
        ) : null}
        {groups.length === 0 && ungrouped.length === 0 ? (
          <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
            Записей пока нет
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Наименование</TableHead>
                {canManage ? <TableHead className="text-right">Действия</TableHead> : null}
              </TableRow>
            </TableHeader>
            <TableBody>
              {groups.map((group: AuditoriumGroup) => (
                <Fragment key={group.id}>
                  <TableRow className="bg-muted/50">
                    <TableCell className="font-semibold">{group.name}</TableCell>
                    <TableCell className="w-24">
                      {canManage ? (
                        <div className="flex justify-end gap-1">
                          <AuditoriumDialog
                            planId={planId}
                            groups={groups}
                            isPending={isPending}
                            defaultGroupId={group.id}
                            onSubmit={handleCreateAuditorium}
                          />
                          <AuditoriumGroupDialog
                            isPending={isPending}
                            group={group}
                            onSubmit={handleUpdateGroup}
                          />
                          <DeleteDirectoryDialog
                            entityLabel="группу аудиторий"
                            name={group.name}
                            successMessage="Группа удалена"
                            errorMessage="Не удалось удалить группу"
                            isPending={isPending}
                            ariaLabel={`Удалить группу ${group.name}`}
                            onConfirm={async () => {
                              await deleteGroupMutation.mutateAsync(group.id)
                            }}
                          />
                        </div>
                      ) : null}
                    </TableCell>
                  </TableRow>
                  {renderGroupAuditoriums(group.id)}
                </Fragment>
              ))}
              {ungrouped.map((auditorium) => (
                <TableRow key={auditorium.id}>
                  <TableCell>{auditorium.name}</TableCell>
                  <TableCell className="w-24">
                    {canManage ? (
                      <div className="flex justify-end gap-1">
                        <AuditoriumDialog
                          planId={planId}
                          groups={groups}
                          isPending={isPending}
                          auditorium={auditorium}
                          onSubmit={handleCreateAuditorium}
                        />
                        <DeleteDirectoryDialog
                          entityLabel="аудиторию"
                          name={auditorium.name}
                          successMessage="Аудитория удалена"
                          errorMessage="Не удалось удалить аудиторию"
                          isPending={isPending}
                          ariaLabel={`Удалить аудиторию ${auditorium.name}`}
                          onConfirm={async () => {
                            await deleteAuditoriumMutation.mutateAsync(auditorium.id)
                          }}
                        />
                      </div>
                    ) : null}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  )
}
