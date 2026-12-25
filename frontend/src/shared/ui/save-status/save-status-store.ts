import { useSyncExternalStore } from 'react'

export type SaveStatus = 'idle' | 'saving' | 'saved' | 'error'

/** Через сколько миллисекунд после успешного сохранения индикатор исчезает. */
const SAVED_HIDE_DELAY_MS = 2000
/** Через сколько миллисекунд после ошибки индикатор исчезает. */
const ERROR_HIDE_DELAY_MS = 4000

let status: SaveStatus = 'idle'
let hideTimer: ReturnType<typeof setTimeout> | null = null
let inFlightCount = 0
const listeners = new Set<() => void>()

function setStatus(next: SaveStatus): void {
  if (status === next) return
  status = next
  listeners.forEach((listener) => {
    listener()
  })
}

function clearHideTimer(): void {
  if (hideTimer) {
    clearTimeout(hideTimer)
    hideTimer = null
  }
}

function scheduleHide(delayMs: number): void {
  clearHideTimer()
  hideTimer = setTimeout(() => {
    hideTimer = null
    setStatus('idle')
  }, delayMs)
}

/** Данные отправляются на сервер: показать «Сохранение». */
export function notifySaving(): void {
  clearHideTimer()
  inFlightCount += 1
  setStatus('saving')
}

/**
 * Данные успешно сохранены: показать «Сохранено» и через пару секунд скрыть.
 * Если параллельно идут другие сохранения (например, в КТП сохраняется сразу
 * несколько занятий), «Сохранено» показывается только после последнего.
 */
export function notifySaved(): void {
  if (inFlightCount > 0) inFlightCount -= 1
  if (inFlightCount > 0) {
    setStatus('saving')
    return
  }
  scheduleHide(SAVED_HIDE_DELAY_MS)
  setStatus('saved')
}

/** Сохранить не удалось: показать ошибку (цветом деструктивной темы) и скрыть. */
export function notifySaveError(): void {
  if (inFlightCount > 0) inFlightCount -= 1
  scheduleHide(ERROR_HIDE_DELAY_MS)
  setStatus('error')
}

/** Сбросить статус. Используется только в тестах: стор — глобальный синглтон. */
export function resetSaveStatus(): void {
  clearHideTimer()
  inFlightCount = 0
  setStatus('idle')
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

function getSnapshot(): SaveStatus {
  return status
}

/** Текущий статус автосохранения; обновляется из любого места приложения. */
export function useSaveStatus(): SaveStatus {
  return useSyncExternalStore(subscribe, getSnapshot, getSnapshot)
}
