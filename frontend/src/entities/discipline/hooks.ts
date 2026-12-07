import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { invalidatePlans } from '@/api/invalidate-plan'
import { queryKeys } from '@/api/query-keys'
import { disciplineApi } from '@/entities/discipline/api'
import type {
  CreateDisciplineCompetencyRequest,
  CreateDisciplineControlRequest,
  CreateDisciplineRequest,
  CreateDisciplineSemesterRequest,
  UpdateDisciplineCompetencyRequest,
  UpdateDisciplineControlRequest,
  UpdateDisciplineRequest,
  UpdateDisciplineSemesterRequest,
} from '@/entities/discipline/types'

export function useDisciplinesQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.disciplineList(planId),
    queryFn: () => disciplineApi.list(planId),
    enabled,
  })
}

export function useDisciplineSemestersQuery(disciplineId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.disciplineSemesterList(disciplineId),
    queryFn: () => disciplineApi.listSemesters({ discipline_id: disciplineId }),
    enabled,
  })
}

export function useDisciplineControlsQuery(disciplineId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.disciplineControlList(disciplineId),
    queryFn: () => disciplineApi.listControls({ discipline_id: disciplineId }),
    enabled,
  })
}

export function useDisciplineCompetenciesQuery(disciplineId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.disciplineCompetencyList(disciplineId),
    queryFn: () => disciplineApi.listCompetencies({ discipline_id: disciplineId }),
    enabled,
  })
}

export function useCreateDisciplineMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateDisciplineRequest) => disciplineApi.create(payload),
    onSuccess: async (_discipline, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineList(variables.plan_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdateDisciplineMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string
      payload: UpdateDisciplineRequest
      planId: string
    }) => disciplineApi.update(id, payload),
    onSuccess: async (_discipline, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineList(variables.planId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeleteDisciplineMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }: { id: string; planId: string }) => disciplineApi.remove(id),
    onSuccess: async (_result, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineList(variables.planId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useCreateDisciplineSemesterMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateDisciplineSemesterRequest) => disciplineApi.createSemester(payload),
    onSuccess: async (_semester, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineSemesterList(variables.discipline_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdateDisciplineSemesterMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string
      payload: UpdateDisciplineSemesterRequest
      disciplineId: string
    }) => disciplineApi.updateSemester(id, payload),
    onSuccess: async (_semester, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineSemesterList(variables.disciplineId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeleteDisciplineSemesterMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }: { id: string; disciplineId: string }) => disciplineApi.removeSemester(id),
    onSuccess: async (_result, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineSemesterList(variables.disciplineId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useCreateDisciplineControlMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateDisciplineControlRequest) => disciplineApi.createControl(payload),
    onSuccess: async (_control, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineControlList(variables.discipline_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdateDisciplineControlMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string
      payload: UpdateDisciplineControlRequest
      disciplineId: string
    }) => disciplineApi.updateControl(id, payload),
    onSuccess: async (_control, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineControlList(variables.disciplineId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeleteDisciplineControlMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }: { id: string; disciplineId: string }) => disciplineApi.removeControl(id),
    onSuccess: async (_result, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineControlList(variables.disciplineId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useCreateDisciplineCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateDisciplineCompetencyRequest) =>
      disciplineApi.createCompetency(payload),
    onSuccess: async (_link, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineCompetencyList(variables.discipline_id),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useUpdateDisciplineCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string
      payload: UpdateDisciplineCompetencyRequest
      disciplineId: string
    }) => disciplineApi.updateCompetency(id, payload),
    onSuccess: async (_link, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineCompetencyList(variables.disciplineId),
      })
      await invalidatePlans(queryClient)
    },
  })
}

export function useDeleteDisciplineCompetencyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }: { id: string; disciplineId: string }) =>
      disciplineApi.removeCompetency(id),
    onSuccess: async (_result, variables) => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.disciplineCompetencyList(variables.disciplineId),
      })
      await invalidatePlans(queryClient)
    },
  })
}
