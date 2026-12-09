import { apiClient } from '@/api/client'
import type {
  AiModel,
  AiProviderRequest,
  AiSettings,
  AiTestResult,
  UpdateAiSettingsRequest,
} from '@/entities/aiSettings/types'
export const aiSettingsApi = {
  get: async (): Promise<AiSettings> => (await apiClient.get<AiSettings>('/settings/ai')).data,
  update: async (payload: UpdateAiSettingsRequest): Promise<AiSettings> =>
    (await apiClient.put<AiSettings>('/settings/ai', payload)).data,
  // Ссылка и ключ из формы позволяют проверить соединение до сохранения.
  models: async (payload: AiProviderRequest = {}): Promise<AiModel[]> =>
    (await apiClient.post<AiModel[]>('/settings/ai/models', payload)).data,
  test: async (payload: AiProviderRequest = {}): Promise<AiTestResult> =>
    (await apiClient.post<AiTestResult>('/settings/ai/test', payload)).data,
}
