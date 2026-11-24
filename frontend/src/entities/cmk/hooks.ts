import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { cmkApi } from '@/entities/cmk/api'
import type { CreateCmkRequest, UpdateCmkRequest } from '@/entities/cmk/types'

export function useCmksQuery() {
  return useQuery({
    queryKey: queryKeys.cmks,
    queryFn: cmkApi.list,
    staleTime: 5 * 60 * 1000,
  })
}

export function useCreateCmkMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateCmkRequest) => cmkApi.create(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.cmks })
    },
  })
}

export function useUpdateCmkMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdateCmkRequest }) =>
      cmkApi.update(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.cmks })
    },
  })
}

export function useDeleteCmkMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => cmkApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.cmks })
    },
  })
}
