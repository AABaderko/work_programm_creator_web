import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { invalidatePlans } from '@/api/invalidate-plan'
import { queryKeys } from '@/api/query-keys'
import { planSectionApi } from '@/entities/planSection/api'
import type {
  CreatePlanSectionRequest,
  UpdatePlanSectionRequest,
} from '@/entities/planSection/types'

export function usePlanSectionsQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.planSectionList(planId),
    queryFn: () => planSectionApi.list({ plan_id: planId, limit: 500 }),
    enabled,
  })
}

export function useCreatePlanSectionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreatePlanSectionRequest) => planSectionApi.create(payload),
    onSuccess: async (_section, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.planSectionList(variables.plan_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdatePlanSectionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdatePlanSectionRequest }) =>
      planSectionApi.update(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.planSections })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeletePlanSectionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => planSectionApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.planSections })
      await invalidatePlans(queryClient)
    },
  })
}
