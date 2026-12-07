import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { educationalPlanApi } from '@/entities/educationalPlan/api'
import type {
  CreateEducationalPlanRequest,
  EducationalPlanQuery,
  ImportEducationalPlanRequest,
  UpdateEducationalPlanRequest,
} from '@/entities/educationalPlan/types'

export function useEducationalPlansQuery(params: EducationalPlanQuery, enabled = true) {
  return useQuery({
    queryKey: queryKeys.educationalPlanList(params),
    queryFn: () => educationalPlanApi.list(params),
    placeholderData: keepPreviousData,
    enabled,
  })
}

export function useEducationalPlanYearsQuery() {
  return useQuery({
    queryKey: [...queryKeys.educationalPlans, 'years'] as const,
    queryFn: () => educationalPlanApi.years(),
    staleTime: 5 * 60 * 1000,
  })
}

export function useEducationalPlanQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.educationalPlan(planId),
    queryFn: () => educationalPlanApi.get(planId),
    enabled,
  })
}

export function useCreateEducationalPlanMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateEducationalPlanRequest) => educationalPlanApi.create(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.educationalPlans })
      await queryClient.invalidateQueries({ queryKey: queryKeys.specialtyDepartments })
    },
  })
}

export function useImportEducationalPlanMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: ImportEducationalPlanRequest) => educationalPlanApi.import(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.educationalPlans })
      await queryClient.invalidateQueries({ queryKey: queryKeys.specialtyDepartments })
    },
  })
}

export function useUpdateEducationalPlanMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateEducationalPlanRequest }) =>
      educationalPlanApi.update(id, payload),
    onSuccess: async (_plan, variables) => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.educationalPlans })
      await queryClient.invalidateQueries({ queryKey: queryKeys.specialtyDepartments })
      await queryClient.invalidateQueries({ queryKey: queryKeys.educationalPlan(variables.id) })
    },
  })
}

export function useDeleteEducationalPlanMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => educationalPlanApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.educationalPlans })
      await queryClient.invalidateQueries({ queryKey: queryKeys.specialtyDepartments })
    },
  })
}
