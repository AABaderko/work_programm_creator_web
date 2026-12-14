import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { ensureSessionToken } from '@/api/token'
import { feedbackApi } from '@/entities/feedback/api'
import type { FeedbackFormValues } from '@/entities/feedback/schema'
import type { FeedbackQuery } from '@/entities/feedback/types'

/** Свои обращения и ответы администратора. */
export function useMyFeedbackQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.feedbackMine,
    queryFn: () => feedbackApi.listMine(),
    staleTime: 30 * 1000,
    enabled,
  })
}

/** Счётчик непрочитанных ответов для значка в навигации. */
export function useFeedbackUnreadQuery() {
  return useQuery({
    queryKey: queryKeys.feedbackUnread,
    queryFn: async () => {
      // Без токена (например, при выходе) сразу ошибка вместо 401 в сети.
      ensureSessionToken()
      return feedbackApi.unreadCount()
    },
    staleTime: 15 * 1000,
    refetchInterval: 30 * 1000,
  })
}

/** Все обращения пользователей (только для администраторов). */
export function useFeedbackListQuery(query: FeedbackQuery = {}) {
  return useQuery({
    queryKey: queryKeys.feedbackList(query),
    queryFn: () => feedbackApi.list(query),
    staleTime: 30 * 1000,
  })
}

export function useCreateFeedbackMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (values: FeedbackFormValues) => feedbackApi.create(values),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.feedback })
    },
  })
}

export function useReplyFeedbackMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ feedbackId, reply }: { feedbackId: string; reply: string }) =>
      feedbackApi.reply(feedbackId, reply),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.feedback })
    },
  })
}

export function useMarkFeedbackReadMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (feedbackId: string) => feedbackApi.markRead(feedbackId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.feedback })
    },
  })
}
