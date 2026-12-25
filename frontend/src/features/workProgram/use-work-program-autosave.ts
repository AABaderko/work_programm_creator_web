import { useCallback, useEffect, useRef } from 'react'
import { tokenStorage } from '@/api/token'
import { useUpdateWorkProgramMutation } from '@/entities/workProgram/hooks'
import type { UpdateWorkProgramRequest } from '@/entities/workProgram/types'
import { env } from '@/shared/config/env'
import { notifySaveError, notifySaved, notifySaving } from '@/shared/ui/save-status'

const SAVE_DELAY_MS = 700

/**
 * Автосохранение этапа: изменения объединяются и отправляются после паузы.
 * `flush` нужен перед переходом на следующий этап, чтобы проверка увидела данные.
 */
export function useWorkProgramAutosave(workProgramId: string) {
  const mutation = useUpdateWorkProgramMutation(workProgramId)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const pendingRef = useRef<UpdateWorkProgramRequest>({})
  const inFlightRef = useRef<Promise<unknown> | null>(null)
  // Payload запроса, который прямо сейчас летит на сервер: если страницу закроют,
  // его повторно отправит sendOnUnload.
  const flightPayloadRef = useRef<UpdateWorkProgramRequest>({})
  const mutationRef = useRef(mutation)
  mutationRef.current = mutation

  const flush = useCallback(async (): Promise<void> => {
    if (timerRef.current) {
      clearTimeout(timerRef.current)
      timerRef.current = null
    }
    if (inFlightRef.current) {
      await inFlightRef.current
    }
    const payload = pendingRef.current
    pendingRef.current = {}
    if (Object.keys(payload).length === 0) return
    notifySaving()
    const request = mutationRef.current
      .mutateAsync(payload)
      .then(() => {
        notifySaved()
      })
      .catch((error: unknown) => {
        notifySaveError()
        throw error
      })
    flightPayloadRef.current = payload
    inFlightRef.current = request
      .catch(() => undefined)
      .finally(() => {
        inFlightRef.current = null
        if (flightPayloadRef.current === payload) flightPayloadRef.current = {}
      })
    await request
  }, [])

  // При выгрузке страницы (обновление, закрытие, переход) браузер обрывает
  // обычные XHR-запросы. Накопленный, но ещё не отправленный payload и запрос
  // в полёте дублируем через fetch с keepalive — он уйдёт даже после закрытия.
  const sendOnUnload = useCallback((): void => {
    const payload = { ...flightPayloadRef.current, ...pendingRef.current }
    if (Object.keys(payload).length === 0) return
    flightPayloadRef.current = {}
    pendingRef.current = {}
    const token = tokenStorage.get()
    void fetch(`${env.apiUrl}/work-programs/${workProgramId}`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(payload),
      keepalive: true,
    }).catch(() => undefined)
  }, [workProgramId])

  useEffect(() => {
    const handleUnload = (): void => sendOnUnload()
    window.addEventListener('pagehide', handleUnload)
    window.addEventListener('beforeunload', handleUnload)
    return () => {
      window.removeEventListener('pagehide', handleUnload)
      window.removeEventListener('beforeunload', handleUnload)
    }
  }, [sendOnUnload])

  const save = useCallback(
    (patch: UpdateWorkProgramRequest): void => {
      pendingRef.current = { ...pendingRef.current, ...patch }
      if (timerRef.current) clearTimeout(timerRef.current)
      timerRef.current = setTimeout(() => {
        void flush()
      }, SAVE_DELAY_MS)
    },
    [flush],
  )

  useEffect(
    () => () => {
      if (timerRef.current) clearTimeout(timerRef.current)
      const payload = pendingRef.current
      pendingRef.current = {}
      if (Object.keys(payload).length > 0) {
        mutationRef.current.mutate(payload)
      }
    },
    [],
  )

  return {
    save,
    flush,
    isSaving: mutation.isPending,
    error: mutation.error,
  }
}
