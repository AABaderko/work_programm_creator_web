import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { THEME_PRESETS } from '@/entities/appearance/lib/theme-presets'
import {
  useUpdateUserAppearanceMutation,
  useUserAppearanceQuery,
} from '@/entities/appearance/hooks'
import type { ThemeMode, ThemeName } from '@/entities/appearance/types'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'
import { cn } from '@/shared/lib/utils'

const THEME_MODES: Array<{ value: ThemeMode; label: string; description: string }> = [
  {
    value: 'system',
    label: 'Системная',
    description: 'Как в системе или браузере',
  },
  { value: 'light', label: 'Светлая', description: 'Всегда светлая тема' },
  { value: 'dark', label: 'Тёмная', description: 'Всегда тёмная тема' },
]

/** Личные настройки внешнего вида: своя палитра и переключатель светлой/тёмной темы. */
export function UserAppearanceSettings(): JSX.Element {
  const appearanceQuery = useUserAppearanceQuery()
  const appearance = appearanceQuery.data
  const updateAppearance = useUpdateUserAppearanceMutation()

  const handleSelectTheme = async (theme: ThemeName | null): Promise<void> => {
    if (!appearance || theme === appearance.theme) return
    try {
      await updateAppearance.mutateAsync({ theme, mode: appearance.mode })
      toast.success(theme === null ? 'Включена тема сайта по умолчанию' : 'Палитра обновлена')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить палитру'))
    }
  }

  const handleSelectMode = async (mode: ThemeMode): Promise<void> => {
    if (!appearance || mode === appearance.mode) return
    try {
      await updateAppearance.mutateAsync({ theme: appearance.theme, mode })
      toast.success(
        mode === 'dark'
          ? 'Включена тёмная тема'
          : mode === 'light'
            ? 'Включена светлая тема'
            : 'Тема следует настройкам системы',
      )
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить режим темы'))
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Личная тема</CardTitle>
        <CardDescription>
          Настройки действуют только для вас. По умолчанию используется палитра сайта и тема системы
          (браузера).
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        {appearanceQuery.isPending ? <Spinner label="Загружаем настройки..." /> : null}
        <div>
          <p className="mb-2 text-sm font-medium">Цветовая палитра</p>
          <div className="flex flex-wrap gap-3" role="radiogroup" aria-label="Личная палитра">
            <button
              type="button"
              role="radio"
              aria-checked={appearance?.theme === null}
              disabled={updateAppearance.isPending}
              onClick={() => void handleSelectTheme(null)}
              className={cn(
                'flex w-40 flex-col items-center justify-center gap-2 rounded-md border p-3 transition-colors',
                appearance?.theme === null
                  ? 'border-primary ring-2 ring-primary/40'
                  : 'hover:bg-accent',
                'cursor-pointer',
              )}
            >
              <span className="text-sm font-medium">Как на сайте</span>
              <span className="text-xs text-muted-foreground">Тема по умолчанию</span>
            </button>
            {THEME_PRESETS.map((preset) => {
              const selected = appearance?.theme === preset.name
              const color = preset.vars['--primary']
              return (
                <button
                  key={preset.name}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  disabled={updateAppearance.isPending}
                  onClick={() => void handleSelectTheme(preset.name)}
                  className={cn(
                    'flex w-40 flex-col items-center gap-2 rounded-md border p-3 transition-colors',
                    selected ? 'border-primary ring-2 ring-primary/40' : 'hover:bg-accent',
                    'cursor-pointer',
                  )}
                >
                  <span
                    className="h-10 w-full rounded-md"
                    style={color ? { backgroundColor: `hsl(${color})` } : undefined}
                    aria-hidden="true"
                  />
                  <span className="text-sm font-medium">{preset.label}</span>
                </button>
              )
            })}
          </div>
        </div>
        <div>
          <p className="mb-2 text-sm font-medium">Тёмная и светлая тема</p>
          <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Режим темы">
            {THEME_MODES.map((option) => {
              const selected = appearance?.mode === option.value
              return (
                <button
                  key={option.value}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  title={option.description}
                  disabled={updateAppearance.isPending}
                  onClick={() => void handleSelectMode(option.value)}
                  className={cn(
                    'rounded-md border px-4 py-2 text-sm font-medium transition-colors',
                    selected ? 'border-primary ring-2 ring-primary/40' : 'hover:bg-accent',
                    'cursor-pointer',
                  )}
                >
                  {option.label}
                </button>
              )
            })}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
