import { apiClient } from '@/api/client'
import type {
  CalendarPlan,
  CalendarPlanCreatePayload,
  CalendarPlanDetail,
  CalendarPlanListResponse,
  CalendarPlanSettings,
  CalendarPlanUpdatePayload,
  LessonKindConfig,
  LessonPartialPayload,
  LessonWritePayload,
} from './types'

export const calendarPlansApi = {
  list: async (params?: {
    work_program_id?: string
    only_own?: boolean
    skip?: number
    limit?: number
  }): Promise<CalendarPlanListResponse> =>
    (await apiClient.get<CalendarPlanListResponse>('/calendar-plans', { params })).data,

  get: async (id: string): Promise<CalendarPlanDetail> =>
    (await apiClient.get<CalendarPlanDetail>(`/calendar-plans/${id}`)).data,

  create: async (payload: CalendarPlanCreatePayload): Promise<CalendarPlan[]> =>
    (await apiClient.post<CalendarPlan[]>('/calendar-plans', payload)).data,

  update: async (id: string, payload: CalendarPlanUpdatePayload): Promise<CalendarPlan> =>
    (await apiClient.patch<CalendarPlan>(`/calendar-plans/${id}`, payload)).data,

  updateLesson: async (
    id: string,
    lessonId: string,
    payload: LessonPartialPayload,
  ): Promise<CalendarPlanDetail> =>
    (
      await apiClient.patch<CalendarPlanDetail>(
        `/calendar-plans/${id}/lessons/${lessonId}`,
        payload,
      )
    ).data,

  replaceLessons: async (id: string, lessons: LessonWritePayload[]): Promise<CalendarPlanDetail> =>
    (await apiClient.put<CalendarPlanDetail>(`/calendar-plans/${id}/lessons`, lessons)).data,

  generate: async (id: string): Promise<CalendarPlan> =>
    (await apiClient.post<CalendarPlan>(`/calendar-plans/${id}/generate`)).data,

  downloadFile: async (id: string, kind: 'docx' | 'pdf'): Promise<Blob> =>
    (await apiClient.get<Blob>(`/calendar-plans/${id}/file/${kind}`, { responseType: 'blob' }))
      .data,

  fileViewUrl: (id: string, kind: 'docx' | 'pdf'): string =>
    `${apiClient.defaults.baseURL ?? '/api/v1'}/calendar-plans/${id}/file/${kind}?inline=1`,

  /** Просмотр в новой вкладке: файл загружается с токеном и открывается как blob. */
  openInNewTab: async (id: string, kind: 'docx' | 'pdf'): Promise<void> => {
    const blob = await calendarPlansApi.downloadFile(id, kind)
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank')
    window.setTimeout(() => URL.revokeObjectURL(url), 60_000)
  },

  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/calendar-plans/${id}`)
  },

  getSettings: async (): Promise<CalendarPlanSettings> =>
    (await apiClient.get<CalendarPlanSettings>('/calendar-plans/settings')).data,

  updateSettings: async (lessonKinds: LessonKindConfig[]): Promise<CalendarPlanSettings> =>
    (
      await apiClient.put<CalendarPlanSettings>('/calendar-plans/settings', {
        lesson_kinds: lessonKinds,
      })
    ).data,
}
