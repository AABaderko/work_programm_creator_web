/** Тип обращения в обратную связь. */
export type FeedbackType = 'question' | 'error' | 'suggestion'

/** Статус обработки обращения администратором. */
export type FeedbackStatus = 'new' | 'answered'

/** Краткое представление автора обращения и ответившего администратора. */
export interface FeedbackUser {
  id: string
  login: string
  /** Краткая запись ФИО: «Фамилия И.О.». */
  short_name: string
}

/** Обращение пользователя с ответом администратора. */
export interface Feedback {
  id: string
  type: FeedbackType
  page_url: string
  page_title: string
  message: string
  error_details: string
  status: FeedbackStatus
  admin_reply: string
  replied_at: string | null
  user_read_at: string | null
  created_at: string
  updated_at: string
  user: FeedbackUser
  replied_by: FeedbackUser | null
}

export interface FeedbackListResponse {
  items: Feedback[]
  total: number
}

export interface FeedbackUnreadResponse {
  count: number
}

export interface FeedbackQuery {
  status?: FeedbackStatus
  type?: FeedbackType
  search?: string
  skip?: number
  limit?: number
}

export interface CreateFeedbackRequest {
  type: FeedbackType
  page_url: string
  page_title: string
  message: string
  error_details: string
}

export const FEEDBACK_TYPE_LABELS: Record<FeedbackType, string> = {
  question: 'Вопрос',
  error: 'Ошибка',
  suggestion: 'Предложение',
}

export const FEEDBACK_STATUS_LABELS: Record<FeedbackStatus, string> = {
  new: 'Новое',
  answered: 'Есть ответ',
}
