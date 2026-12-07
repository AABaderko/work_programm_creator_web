import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { invalidatePlans } from '@/api/invalidate-plan'
import { queryKeys } from '@/api/query-keys'
import { practiceApi } from '@/entities/practice/api'
import type {
  CreatePracticeCompetencyRequest,
  CreatePracticeRequest,
  CreatePracticeSemesterRequest,
  UpdatePracticeCompetencyRequest,
  UpdatePracticeRequest,
  UpdatePracticeSemesterRequest,
} from '@/entities/practice/types'

export function usePracticesQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.practiceList(planId),
    queryFn: () => practiceApi.list(planId),
    enabled,
  })
}

export function usePracticeSemestersQuery(practiceId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.practiceSemesterList(practiceId),
    queryFn: () => practiceApi.listSemesters({ practice_id: practiceId }),
    enabled,
  })
}

export function usePracticeCompetenciesQuery(practiceId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.practiceCompetencyList(practiceId),
    queryFn: () => practiceApi.listCompetencies({ practice_id: practiceId }),
    enabled,
  })
}

export function useCreatePracticeMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreatePracticeRequest) => practiceApi.create(payload),
    onSuccess: async (_practice, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.practiceList(variables.plan_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdatePracticeMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdatePracticeRequest; planId: string }) =>
      practiceApi.update(id, payload),
    onSuccess: async (_practice, variables) => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.practiceList(variables.planId) })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeletePracticeMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }: { id: string; planId: string }) => practiceApi.remove(id),
    onSuccess: async (_result, variables) => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.practiceList(variables.planId) })
      await invalidatePlans(queryClient)
    },
  })
}

export function useCreatePracticeSemesterMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreatePracticeSemesterRequest) => practiceApi.createSemester(payload),
    onSuccess: async (_semester, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.practiceSemesterList(variables.practice_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdatePracticeSemesterMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string
      payload: UpdatePracticeSemesterRequest
      practiceId: string
    }) => practiceApi.updateSemester(id, payload),
    onSuccess: async (_semester, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.practiceSemesterList(variables.practiceId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeletePracticeSemesterMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }: { id: string; practiceId: string }) => practiceApi.removeSemester(id),
    onSuccess: async (_result, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.practiceSemesterList(variables.practiceId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useCreatePracticeCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreatePracticeCompetencyRequest) => practiceApi.createCompetency(payload),
    onSuccess: async (_link, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.practiceCompetencyList(variables.practice_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdatePracticeCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string
      payload: UpdatePracticeCompetencyRequest
      practiceId: string
    }) => practiceApi.updateCompetency(id, payload),
    onSuccess: async (_link, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.practiceCompetencyList(variables.practiceId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeletePracticeCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }: { id: string; practiceId: string }) => practiceApi.removeCompetency(id),
    onSuccess: async (_result, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.practiceCompetencyList(variables.practiceId),
      })
      await invalidatePlans(queryClient)
    },
  })
}
