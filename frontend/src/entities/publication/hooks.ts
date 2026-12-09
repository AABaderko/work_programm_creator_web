import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { publicationApi } from '@/entities/publication/api'
import type { PublicationFormValues } from '@/entities/publication/schema'
import type { PublicationQuery } from '@/entities/publication/types'

export function usePublicationsQuery(query: PublicationQuery = {}) {
  return useQuery({
    queryKey: [...queryKeys.publications, 'list', query] as const,
    queryFn: () => publicationApi.list(query),
    staleTime: 60 * 1000,
  })
}

export function useCreatePublicationMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (values: PublicationFormValues) => publicationApi.create(values),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.publications })
    },
  })
}

export function useUpdatePublicationMutation(publicationId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (values: PublicationFormValues) => publicationApi.update(publicationId, values),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.publications })
    },
  })
}

export function useDeletePublicationMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (publicationId: string) => publicationApi.remove(publicationId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.publications })
    },
  })
}
