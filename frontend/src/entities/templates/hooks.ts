import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { templatesApi } from './api'

export function useTemplatesQuery() {
  return useQuery({
    queryKey: queryKeys.templates,
    queryFn: () => templatesApi.list(),
    staleTime: 60 * 1000,
  })
}

export function useUploadTemplateFileMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ templateId, file }: { templateId: string; file: File }) =>
      templatesApi.uploadFile(templateId, file),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.templates })
    },
  })
}
