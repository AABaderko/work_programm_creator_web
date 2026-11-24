import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { positionApi } from '@/entities/position/api'
import type { CreatePositionRequest, UpdatePositionRequest } from '@/entities/position/types'

export function usePositionsQuery() {
  return useQuery({
    queryKey: queryKeys.positions,
    queryFn: positionApi.list,
    staleTime: 5 * 60 * 1000,
  })
}

export function useCreatePositionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreatePositionRequest) => positionApi.create(payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.positions })
    },
  })
}

export function useUpdatePositionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: UpdatePositionRequest }) =>
      positionApi.update(id, payload),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.positions })
    },
  })
}

export function useDeletePositionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => positionApi.remove(id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.positions })
    },
  })
}
