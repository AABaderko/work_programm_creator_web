import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { invalidatePlans } from '@/api/invalidate-plan'
import { queryKeys } from '@/api/query-keys'
import { competencyApi } from '@/entities/competency/api'
import type { CreateCompetencyRequest, UpdateCompetencyRequest } from '@/entities/competency/types'

export function useCompetenciesQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.competencyList(planId),
    queryFn: () => competencyApi.list({ plan_id: planId, limit: 1000 }),
    enabled,
  })
}

export function useCreateCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateCompetencyRequest) => competencyApi.create(payload),
    onSuccess: async (_competency, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.competencyList(variables.plan_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdateCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateCompetencyRequest }) =>
      competencyApi.update(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.competencies })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeleteCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => competencyApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.competencies })
      await invalidatePlans(queryClient)
    },
  })
}
