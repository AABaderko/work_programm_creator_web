import { useCallback, useEffect, useRef } from 'react'
import { useUpdateWorkProgramMutation } from '@/entities/workProgram/hooks'
import type { UpdateWorkProgramRequest } from '@/entities/workProgram/types'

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
    const request = mutationRef.current.mutateAsync(payload)
    inFlightRef.current = request
      .catch(() => undefined)
      .finally(() => {
        inFlightRef.current = null
      })
    await request
  }, [])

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
