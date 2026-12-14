import { apiClient } from '@/api/client'
import type {
  SiteAppearance,
  UpdateAppearanceRequest,
  UpdateUserAppearanceRequest,
  UserAppearance,
} from '@/entities/appearance/types'

export const appearanceApi = {
  get: async (): Promise<SiteAppearance> =>
    (await apiClient.get<SiteAppearance>('/appearance')).data,
  update: async (payload: UpdateAppearanceRequest): Promise<SiteAppearance> =>
    (await apiClient.put<SiteAppearance>('/appearance', payload)).data,
  getMe: async (): Promise<UserAppearance> =>
    (await apiClient.get<UserAppearance>('/appearance/me')).data,
  updateMe: async (payload: UpdateUserAppearanceRequest): Promise<UserAppearance> =>
    (await apiClient.put<UserAppearance>('/appearance/me', payload)).data,
  uploadLogo: async (file: File): Promise<SiteAppearance> => {
    const data = new FormData()
    data.append('file', file)
    return (await apiClient.post<SiteAppearance>('/appearance/logo', data)).data
  },
  removeLogo: async (): Promise<SiteAppearance> =>
    (await apiClient.delete<SiteAppearance>('/appearance/logo')).data,
  getLogoBlob: async (): Promise<Blob> =>
    (await apiClient.get<Blob>('/appearance/logo', { responseType: 'blob' })).data,
  uploadFavicon: async (file: File): Promise<SiteAppearance> => {
    const data = new FormData()
    data.append('file', file)
    return (await apiClient.post<SiteAppearance>('/appearance/favicon', data)).data
  },
  removeFavicon: async (): Promise<SiteAppearance> =>
    (await apiClient.delete<SiteAppearance>('/appearance/favicon')).data,
  getFaviconBlob: async (): Promise<Blob> =>
    (await apiClient.get<Blob>('/appearance/favicon', { responseType: 'blob' })).data,
}
