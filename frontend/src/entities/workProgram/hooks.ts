import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { workProgramApi } from '@/entities/workProgram/api'
import type {
  CreateWorkProgramRequest,
  PracticalComponent,
  UpdateWorkProgramRequest,
  WorkProgramQuery,
} from '@/entities/workProgram/types'

export function useWorkProgramsQuery(params: WorkProgramQuery = {}, enabled = true) {
  return useQuery({
    queryKey: queryKeys.workProgramList(params),
    queryFn: () => workProgramApi.list(params),
    enabled,
  })
}

export function useWorkProgramQuery(workProgramId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.workProgram(workProgramId),
    queryFn: () => workProgramApi.get(workProgramId),
    enabled,
  })
}

export function useAvailableDisciplinesQuery(planId: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.availableDisciplines(planId),
    queryFn: () => workProgramApi.availableDisciplines(planId),
    enabled: Boolean(planId) && enabled,
  })
}

export function useWorkProgramSamplesQuery(workProgramId: string, search?: string) {
  return useQuery({
    queryKey: [...queryKeys.workProgramSamples(workProgramId), search ?? ''],
    queryFn: () => workProgramApi.listSamples(workProgramId, search),
    enabled: Boolean(workProgramId),
  })
}

export function usePracticalSettingsQuery() {
  return useQuery({
    queryKey: queryKeys.practicalSettings,
    queryFn: () => workProgramApi.getPracticalSettings(),
  })
}

export function useUpdatePracticalSettingsMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (components: PracticalComponent[]) =>
      workProgramApi.updatePracticalSettings(components),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.practicalSettings })
    },
  })
}

export function useCreateWorkProgramMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateWorkProgramRequest) => workProgramApi.create(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.workPrograms })
    },
  })
}

export function useDeleteWorkProgramMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (workProgramId: string) => workProgramApi.remove(workProgramId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.workPrograms })
    },
  })
}

export function useUpdateWorkProgramMutation(workProgramId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: UpdateWorkProgramRequest) =>
      workProgramApi.update(workProgramId, payload),
    onSuccess: async (detail) => {
      queryClient.setQueryData(queryKeys.workProgram(workProgramId), detail)
      await queryClient.invalidateQueries({ queryKey: queryKeys.workPrograms })
    },
  })
}

export function useAdvanceWorkProgramMutation(workProgramId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (step: number) => workProgramApi.advance(workProgramId, step),
    onSuccess: async (detail) => {
      queryClient.setQueryData(queryKeys.workProgram(workProgramId), detail)
      await queryClient.invalidateQueries({ queryKey: queryKeys.workPrograms })
    },
  })
}

export function useGenerateWorkProgramMutation(workProgramId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => workProgramApi.generate(workProgramId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.workProgram(workProgramId) })
      await queryClient.invalidateQueries({ queryKey: queryKeys.workPrograms })
    },
  })
}

export function useUploadWorkProgramSampleMutation(workProgramId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => workProgramApi.uploadSample(workProgramId, file),
    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: queryKeys.workProgramSamples(workProgramId),
      })
      await queryClient.invalidateQueries({ queryKey: queryKeys.workProgram(workProgramId) })
    },
  })
}
