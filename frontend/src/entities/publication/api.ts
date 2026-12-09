import type {
  Publication,
  PublicationListResponse,
  PublicationQuery,
} from '@/entities/publication/types'
import type { PublicationFormValues } from '@/entities/publication/schema'
import { apiClient } from '@/api/client'

function withDefaults(values: PublicationFormValues): PublicationFormValues {
  return {
    ...values,
    authors: values.authors ?? '',
    title_info: values.title_info ?? '',
    responsibility: values.responsibility ?? '',
    edition_info: values.edition_info ?? '',
    place: values.place ?? '',
    publisher: values.publisher ?? '',
    pages: values.pages ?? '',
    physical_info: values.physical_info ?? '',
    series: values.series ?? '',
    series_issn: values.series_issn ?? '',
    notes: values.notes ?? '',
    isbn: values.isbn ?? '',
    container_title: values.container_title ?? '',
    issue: values.issue ?? '',
    url: values.url ?? '',
  }
}

function toRequest(values: PublicationFormValues): Record<string, unknown> {
  const request = withDefaults(values)
  return {
    ...request,
    year: values.year ? Number(values.year) : null,
  }
}

export const publicationApi = {
  list: async (query: PublicationQuery = {}): Promise<PublicationListResponse> => {
    const response = await apiClient.get<PublicationListResponse>('/publications', {
      params: query,
    })
    return response.data
  },
  create: async (values: PublicationFormValues): Promise<Publication> =>
    (await apiClient.post<Publication>('/publications', toRequest(values))).data,
  update: async (id: string, values: PublicationFormValues): Promise<Publication> =>
    (await apiClient.patch<Publication>(`/publications/${id}`, toRequest(values))).data,
  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/publications/${id}`)
  },
}
