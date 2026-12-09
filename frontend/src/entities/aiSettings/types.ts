/** Настройки OpenAI-совместимого ИИ (ключ никогда не возвращается целиком). */
export interface AiSettings {
  base_url: string
  model: string
  has_api_key: boolean
  api_key_hint: string | null
  updated_at: string | null
}
/** Пустой api_key или null означает «оставить прежний ключ». */
export interface UpdateAiSettingsRequest {
  base_url?: string | null
  api_key?: string | null
  model?: string | null
}
/** Запрос к провайдеру: пустые поля означают «использовать сохранённые настройки». */
export interface AiProviderRequest {
  base_url?: string | null
  api_key?: string | null
  model?: string | null
}
/** Результат проверки связи с провайдером ИИ. */
export interface AiTestResult {
  ok: boolean
  model: string
  reply: string
}
/** Модель, доступная у провайдера ИИ. */
export interface AiModel {
  id: string
}
