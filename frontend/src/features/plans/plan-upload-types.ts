/** Состояние одного файла в очереди загрузки учебных планов. */
export type PlanUploadStatus = 'ready' | 'uploading' | 'confirm' | 'success' | 'error'

export interface PlanUploadFileStatus {
  state: PlanUploadStatus
  message?: string
}
