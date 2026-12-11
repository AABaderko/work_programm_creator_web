import { apiClient } from '@/api/client'
import type { FeedbackFormValues } from '@/entities/feedback/schema'
import type {
  CreateFeedbackRequest,
  Feedback,
  FeedbackListResponse,
  FeedbackQuery,
  FeedbackUnreadResponse,
} from '@/entities/feedback/types'

export const feedbackApi = {
  create: async (values: FeedbackFormValues): Promise<Feedback> => {
    const request: CreateFeedbackRequest = {
      type: values.type,
      page_url: values.page_url,
      page_title: values.page_title,
      message: values.message,
      error_details: values.error_details,
    }
    return (await apiClient.post<Feedback>('/feedback', request)).data
  },
  listMine: async (): Promise<FeedbackListResponse> =>
    (await apiClient.get<FeedbackListResponse>('/feedback/mine')).data,
  list: async (query: FeedbackQuery = {}): Promise<FeedbackListResponse> =>
    (await apiClient.get<FeedbackListResponse>('/feedback', { params: query })).data,
  reply: async (feedbackId: string, reply: string): Promise<Feedback> =>
    (await apiClient.post<Feedback>(`/feedback/${feedbackId}/reply`, { reply })).data,
  markRead: async (feedbackId: string): Promise<Feedback> =>
    (await apiClient.post<Feedback>(`/feedback/${feedbackId}/read`)).data,
  unreadCount: async (): Promise<FeedbackUnreadResponse> =>
    (await apiClient.get<FeedbackUnreadResponse>('/feedback/unread-count')).data,
}
