import { useState } from 'react'
import type { CSSProperties } from 'react'
import { zodResolver } from '@hookform/resolvers/zod'
import { Loader2, PlugZap, RefreshCw, Save } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { z } from 'zod'
import { getErrorMessage } from '@/api/errors'
import {
  useAiModelsMutation,
  useAiSettingsQuery,
  useAiTestMutation,
  useUpdateAiSettingsMutation,
} from '@/entities/aiSettings/hooks'
import { formatDate } from '@/shared/lib/date'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/ui/select'
import { Spinner } from '@/shared/ui/spinner'
const aiSettingsSchema = z.object({
  base_url: z
    .string()
    .trim()
    .min(1, 'Укажите ссылку на API')
    .url('Ссылка должна быть корректным URL, например https://api.openai.com/v1'),
  model: z.string().trim().min(1, 'Укажите модель'),
  api_key: z.string().trim().max(500).optional(),
})
type AiSettingsFormValues = z.infer<typeof aiSettingsSchema>
/** Форма настроек OpenAI-совместимого ИИ: ссылка, ключ и модель. */
export function AiSettingsForm(): JSX.Element {
  const query = useAiSettingsQuery()
  const saveMutation = useUpdateAiSettingsMutation()
  const modelsMutation = useAiModelsMutation()
  const testMutation = useAiTestMutation()
  const [models, setModels] = useState<string[]>([])
  const {
    register,
    handleSubmit,
    setValue,
    getValues,
    formState: { errors },
  } = useForm<AiSettingsFormValues>({
    resolver: zodResolver(aiSettingsSchema),
    values: {
      base_url: query.data?.base_url ?? '',
      model: query.data?.model ?? '',
      api_key: '',
    },
  })
  if (query.isPending) return <Spinner label="Загружаем настройки..." />
  if (query.isError || !query.data) {
    return <FormError message="Не удалось загрузить настройки ИИ" />
  }
  const settings = query.data
  const handleFetchModels = async (): Promise<void> => {
    const values = getValues()
    const enteredUrl = values.base_url?.trim() ?? ''
    if (enteredUrl && !z.string().trim().url().safeParse(enteredUrl).success) {
      toast.error(
        'Ссылка должна быть корректным URL, например https://api.openai.com/v1',
      )
      return
    }
    try {
      const fetched = await modelsMutation.mutateAsync({
        // Проверяем значения из формы до сохранения: пустые поля
        // означают «взять сохранённые настройки».
        base_url: enteredUrl || null,
        api_key: values.api_key?.trim() || null,
      })
      const ids = fetched.map((model) => model.id)
      setModels(ids)
      if (ids.length > 0) {
        toast.success(`Получено моделей: ${ids.length}`)
        const currentModel = getValues('model')?.trim()
        const firstModel = ids[0]
        if (!currentModel && firstModel) {
          setValue('model', firstModel, { shouldValidate: true })
        }
      } else {
        toast.info('Провайдер не вернул ни одной модели')
      }
    } catch (error) {
      toast.error(
        getErrorMessage(error, 'Не удалось получить список моделей. Проверьте ссылку и ключ.'),
      )
    }
  }
  const handleTest = async (): Promise<void> => {
    const values = getValues()
    const enteredUrl = values.base_url?.trim() ?? ''
    if (enteredUrl && !z.string().trim().url().safeParse(enteredUrl).success) {
      toast.error('Ссылка должна быть корректным URL, например https://api.openai.com/v1')
      return
    }
    const override = {
      base_url: enteredUrl || null,
      api_key: values.api_key?.trim() || null,
      // Проверяем и несохранённую модель из поля.
      model: values.model?.trim() || null,
    }
    try {
      const result = await testMutation.mutateAsync(override)
      toast.success(`ИИ отвечает (${result.model}): «${result.reply}»`)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Проверка не прошла'))
    }
  }
  const onSubmit = handleSubmit(async (values) => {
    try {
      await saveMutation.mutateAsync({
        base_url: values.base_url,
        model: values.model,
        // Пустой ключ сохраняет прежний.
        api_key: values.api_key ? values.api_key : null,
      })
      toast.success('Настройки ИИ сохранены')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить настройки'))
    }
  })
  return (
    <Card>
      <CardHeader>
        <CardTitle>Настройки ИИ</CardTitle>
        <CardDescription>
          Подключение к OpenAI-совместимому API для разбора примерных рабочих программ.
          Ключ хранится на сервере и не показывается целиком.
          {settings.updated_at ? ` Последнее изменение: ${formatDate(settings.updated_at)}.` : ''}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <form
          className="space-y-4"
          onSubmit={(event) => void onSubmit(event)}
          autoComplete="off"
          noValidate
        >
          <div className="space-y-1">
            <Label htmlFor="ai-base-url">Ссылка на API</Label>
            <Input
              id="ai-base-url"
              placeholder="https://api.openai.com/v1"
              autoComplete="off"
              spellCheck={false}
              {...register('base_url')}
            />
            <p className="text-xs text-muted-foreground">
              Базовый URL вида https://host/v1 — к нему автоматически добавится
              /chat/completions. Ссылку и ключ можно проверить кнопками ниже
              без сохранения.
            </p>
            <FormError message={errors.base_url?.message} />
          </div>
          <div className="space-y-1">
            <Label htmlFor="ai-api-key">Ключ API</Label>
            {/* type="text" с маской вместо type="password": иначе браузер
                предлагает сохранить ключ как пароль от «сайта». */}
            <Input
              id="ai-api-key"
              type="text"
              placeholder={
                settings.has_api_key
                  ? `Сохранён ключ ${settings.api_key_hint ?? ''} — введите новый, чтобы заменить`
                  : 'Вставьте ключ провайдера'
              }
              autoComplete="off"
              spellCheck={false}
              // Маска ввода вместо type="password"; свойство есть в браузерах,
              // но пока отсутствует в типах React.
              style={{ WebkitTextSecurity: 'disc' } as CSSProperties}
              {...register('api_key')}
            />
            <FormError message={errors.api_key?.message} />
          </div>
          <div className="space-y-1">
            <Label htmlFor="ai-model">Модель</Label>
            <div className="flex flex-wrap items-center gap-2">
              <Input
                id="ai-model"
                placeholder="например, gpt-4o-mini"
                className="max-w-xs"
                {...register('model')}
              />
              <Button
                type="button"
                variant="outline"
                onClick={() => void handleFetchModels()}
                disabled={modelsMutation.isPending}
              >
                {modelsMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <RefreshCw className="h-4 w-4" />
                )}
                Список моделей
              </Button>
            </div>
            <FormError message={errors.model?.message} />
            {models.length > 0 ? (
              <Select
                value=""
                onValueChange={(value) => {
                  if (!value) return
                  setValue('model', value, { shouldValidate: true })
                }}
              >
                <SelectTrigger className="max-w-xs">
                  <SelectValue placeholder="Выбрать из доступных моделей" />
                </SelectTrigger>
                <SelectContent>
                  {models.map((model) => (
                    <SelectItem key={model} value={model}>
                      {model}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            ) : null}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button type="submit" disabled={saveMutation.isPending}>
              {saveMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Save className="h-4 w-4" />
              )}
              Сохранить настройки
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={() => void handleTest()}
              disabled={testMutation.isPending}
            >
              {testMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <PlugZap className="h-4 w-4" />
              )}
              Проверить ИИ
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
