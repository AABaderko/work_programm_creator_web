import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
import { calendarPlansApi } from './api'
import type {
  CalendarPlanCreatePayload,
  CalendarPlanDetail,
  CalendarPlanUpdatePayload,
  LessonCreatePayload,
  LessonKindConfig,
  LessonMoveDirection,
  LessonPartialPayload,
  LessonWritePayload,
} from './types'

export function useCalendarPlansQuery(params?: { work_program_id?: string; only_own?: boolean }) {
  return useQuery({
    queryKey: queryKeys.calendarPlans.list(params as Record<string, unknown> | undefined),
    queryFn: () => calendarPlansApi.list(params),
  })
}

export function useCalendarPlanQuery(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.calendarPlans.detail(id ?? ''),
    queryFn: () => calendarPlansApi.get(id as string),
    enabled: Boolean(id),
  })
}

export function useCreateCalendarPlanMutation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: CalendarPlanCreatePayload) => calendarPlansApi.create(payload),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.root })
    },
  })
}

export function useUpdateCalendarPlanMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: CalendarPlanUpdatePayload) => calendarPlansApi.update(id, payload),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.root })
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.detail(id) })
    },
  })
}

export function useUpdateCalendarPlanLessonMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ lessonId, payload }: { lessonId: string; payload: LessonPartialPayload }) =>
      calendarPlansApi.updateLesson(id, lessonId, payload),
    onSuccess: (detail) => {
      // Автосохранение: обновляем кэш ответом сервера, чтобы не дёргать форму.
      qc.setQueryData(queryKeys.calendarPlans.detail(id), detail)
    },
  })
}

function applyDetail(qc: QueryClient, id: string, detail: CalendarPlanDetail): void {
  qc.setQueryData(queryKeys.calendarPlans.detail(id), detail)
  void qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.root })
}

export function useCreateCalendarPlanLessonMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: LessonCreatePayload) => calendarPlansApi.createLesson(id, payload),
    onSuccess: (detail) => applyDetail(qc, id, detail),
  })
}

export function useSplitCalendarPlanLessonMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ lessonId, hours }: { lessonId: string; hours: number }) =>
      calendarPlansApi.splitLesson(id, lessonId, { hours }),
    onSuccess: (detail) => applyDetail(qc, id, detail),
  })
}

export function useDeleteCalendarPlanLessonMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (lessonId: string) => calendarPlansApi.deleteLesson(id, lessonId),
    onSuccess: (detail) => applyDetail(qc, id, detail),
  })
}

export function useMoveCalendarPlanLessonMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ lessonId, direction }: { lessonId: string; direction: LessonMoveDirection }) =>
      calendarPlansApi.moveLesson(id, lessonId, direction),
    onSuccess: (detail) => applyDetail(qc, id, detail),
  })
}

export function useReplaceCalendarPlanLessonsMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (lessons: LessonWritePayload[]) => calendarPlansApi.replaceLessons(id, lessons),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.detail(id) })
    },
  })
}

export function useGenerateCalendarPlanMutation(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => calendarPlansApi.generate(id),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.root })
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.detail(id) })
    },
  })
}

export function useDeleteCalendarPlanMutation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => calendarPlansApi.remove(id),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.root })
    },
  })
}

export function useCalendarPlanSettingsQuery() {
  return useQuery({
    queryKey: queryKeys.calendarPlans.settings,
    queryFn: () => calendarPlansApi.getSettings(),
  })
}

export function useUpdateCalendarPlanSettingsMutation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (lessonKinds: LessonKindConfig[]) => calendarPlansApi.updateSettings(lessonKinds),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: queryKeys.calendarPlans.settings })
    },
  })
}
