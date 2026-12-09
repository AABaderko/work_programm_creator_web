import { AiSettingsForm } from '@/features/aiSettings/ai-settings-form'
/** Страница настроек ИИ (OpenAI-совместимый провайдер). */
export default function AiSettingsPage(): JSX.Element {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Настройки ИИ</h1>
        <p className="mt-1 text-muted-foreground">
          Подключение к OpenAI-совместимому API: ссылка, ключ и модель для
          обработки примерных рабочих программ. Доступно администратору.
        </p>
      </div>
      <AiSettingsForm />
    </div>
  )
}
