import { apiClient } from '@/api/client'
import type { DocumentTemplate, TemplateListResponse } from './types'

/** Справочник шаблонов доступен всем, но новые записи создаёт только backend. */
export const templatesApi = {
  list: async (): Promise<TemplateListResponse> =>
    (await apiClient.get<TemplateListResponse>('/templates')).data,
  downloadFile: async (templateId: string): Promise<Blob> =>
    (await apiClient.get<Blob>(`/templates/${templateId}/file`, { responseType: 'blob' })).data,
  uploadFile: async (templateId: string, file: File): Promise<DocumentTemplate> => {
    const data = new FormData()
    data.append('file', file)
    return (await apiClient.post<DocumentTemplate>(`/templates/${templateId}/file`, data)).data
  },
}
