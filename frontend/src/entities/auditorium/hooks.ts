import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { invalidatePlans } from '@/api/invalidate-plan'
import { queryKeys } from '@/api/query-keys'
import { auditoriumApi } from '@/entities/auditorium/api'
import type {
  CreateAuditoriumGroupRequest,
  CreateAuditoriumRequest,
  UpdateAuditoriumGroupRequest,
  UpdateAuditoriumRequest,
} from '@/entities/auditorium/types'
export function useAuditoriumGroupsQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.auditoriumGroupList(planId),
    queryFn: () => auditoriumApi.listGroups({ plan_id: planId, limit: 500 }),
    enabled,
  })
}
export function useAuditoriumsQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.auditoriumList(planId),
    queryFn: () => auditoriumApi.list({ plan_id: planId, limit: 1000 }),
    enabled,
  })
}
export function useCreateAuditoriumGroupMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateAuditoriumGroupRequest) => auditoriumApi.createGroup(payload),
    onSuccess: async (_group, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.auditoriumGroupList(variables.plan_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}
export function useUpdateAuditoriumGroupMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateAuditoriumGroupRequest }) =>
      auditoriumApi.updateGroup(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.auditoriumGroups })
      await invalidatePlans(queryClient)
    },
  })
}
export function useDeleteAuditoriumGroupMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => auditoriumApi.removeGroup(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.auditoriumGroups })
      await queryClient.invalidateQueries({ queryKey: queryKeys.auditoriums })
      await invalidatePlans(queryClient)
    },
  })
}
export function useCreateAuditoriumMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateAuditoriumRequest) => auditoriumApi.create(payload),
    onSuccess: async (_auditorium, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.auditoriumList(variables.plan_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}
export function useUpdateAuditoriumMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateAuditoriumRequest }) =>
      auditoriumApi.update(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.auditoriums })
      await invalidatePlans(queryClient)
    },
  })
}
export function useDeleteAuditoriumMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => auditoriumApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.auditoriums })
      await invalidatePlans(queryClient)
    },
  })
}
