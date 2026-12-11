import { render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

const { toastMock, count } = vi.hoisted(() => ({
  toastMock: vi.fn(),
  count: { value: 1 },
}))

vi.mock('sonner', () => ({ toast: { success: toastMock } }))

vi.mock('@/entities/feedback/hooks', () => ({
  useFeedbackUnreadQuery: () => ({ data: { count: count.value } }),
}))

import { FeedbackReplyNotifier } from '@/features/feedback/feedback-reply-notifier'

describe('FeedbackReplyNotifier', () => {
  it('уведомляет о непрочитанном ответе администратора', () => {
    toastMock.mockReset()
    count.value = 1

    render(<FeedbackReplyNotifier />)

    expect(toastMock).toHaveBeenCalledTimes(1)
    expect(toastMock).toHaveBeenCalledWith(
      'Администратор ответил на ваше обращение',
      expect.objectContaining({ description: expect.stringContaining('Обратную связь') }),
    )
  })

  it('не уведомляет, если непрочитанных ответов нет', () => {
    toastMock.mockReset()
    count.value = 0

    render(<FeedbackReplyNotifier />)

    expect(toastMock).not.toHaveBeenCalled()
  })
})
