import { useRef, useState } from 'react'
import { toast } from 'sonner'
import { ImagePlus, Upload, X } from 'lucide-react'
import { getErrorMessage } from '@/api/errors'
import { useLogoObjectUrl } from '@/entities/appearance/lib/use-logo-object-url'
import { useLogoTone } from '@/entities/appearance/lib/use-logo-tone'
import type { LogoTone } from '@/entities/appearance/lib/logo-luminance'
import { THEME_PRESETS } from '@/entities/appearance/lib/theme-presets'
import {
  useAppearanceFaviconQuery,
  useAppearanceLogoQuery,
  useAppearanceQuery,
  useRemoveFaviconMutation,
  useRemoveLogoMutation,
  useUpdateAppearanceMutation,
  useUploadFaviconMutation,
  useUploadLogoMutation,
} from '@/entities/appearance/hooks'
import type { ThemeName } from '@/entities/appearance/types'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Spinner } from '@/shared/ui/spinner'
import { Switch } from '@/shared/ui/switch'
import { cn } from '@/shared/lib/utils'

interface AppearanceSettingsProps {
  canManage: boolean
}

/** Фон превью: контрастирует с тоном изображения и не зависит от темы.
 *  Тёмное изображение — светлый фон, светлое — тёмный; иначе обычная подложка. */
export function previewBackgroundClass(tone: LogoTone | undefined): string {
  if (tone === 'dark') return 'bg-white'
  if (tone === 'light') return 'bg-zinc-900'
  return 'bg-muted/30'
}

/** Настройки вида сайта: логотип с favicon, название и цветовая палитра. */
export function AppearanceSettings({ canManage }: AppearanceSettingsProps): JSX.Element {
  const appearanceQuery = useAppearanceQuery()
  const appearance = appearanceQuery.data
  const hasLogo = Boolean(appearance?.logo_file_id)
  const hasFavicon = Boolean(appearance?.favicon_file_id)
  const logoQuery = useAppearanceLogoQuery(hasLogo)
  const faviconQuery = useAppearanceFaviconQuery(hasFavicon)
  const logoUrl = useLogoObjectUrl(hasLogo ? logoQuery.data : undefined)
  const faviconUrl = useLogoObjectUrl(hasFavicon ? faviconQuery.data : undefined)
  const logoTone = useLogoTone(logoUrl ?? undefined)
  const faviconTone = useLogoTone(faviconUrl ?? undefined)
  const updateAppearance = useUpdateAppearanceMutation()
  const uploadLogo = useUploadLogoMutation()
  const removeLogo = useRemoveLogoMutation()
  const uploadFavicon = useUploadFaviconMutation()
  const removeFavicon = useRemoveFaviconMutation()

  const logoInputRef = useRef<HTMLInputElement>(null)
  const faviconInputRef = useRef<HTMLInputElement>(null)
  const [siteName, setSiteName] = useState<string>('')
  const [siteNameError, setSiteNameError] = useState<string | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)

  const effectiveSiteName = siteName === '' ? (appearance?.site_name ?? '') : siteName

  const handleSelectTheme = async (theme: ThemeName): Promise<void> => {
    if (!canManage || theme === appearance?.theme) return
    try {
      await updateAppearance.mutateAsync({
        theme,
        site_name: appearance?.site_name ?? '',
        logo_backdrop: appearance?.logo_backdrop ?? true,
      })
      toast.success('Палитра обновлена')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить палитру'))
    }
  }

  const handleToggleBackdrop = async (checked: boolean): Promise<void> => {
    try {
      await updateAppearance.mutateAsync({
        theme: appearance?.theme ?? 'default',
        site_name: appearance?.site_name ?? '',
        logo_backdrop: checked,
      })
      toast.success(checked ? 'Подложка включена' : 'Подложка отключена')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить настройку'))
    }
  }

  const handleSaveSiteName = async (): Promise<void> => {
    setSiteNameError(null)
    const trimmed = effectiveSiteName.trim()
    if (trimmed.length === 0) {
      setSiteNameError('Укажите название сайта')
      return
    }
    try {
      await updateAppearance.mutateAsync({
        theme: appearance?.theme ?? 'default',
        site_name: trimmed,
        logo_backdrop: appearance?.logo_backdrop ?? true,
      })
      setSiteName('')
      toast.success('Название сайта сохранено')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить название сайта'))
    }
  }

  const handleUpload = async (file: File | undefined, kind: 'logo' | 'favicon'): Promise<void> => {
    setUploadError(null)
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setUploadError(
        kind === 'logo'
          ? 'Файл логотипа должен быть изображением'
          : 'Файл favicon должен быть изображением',
      )
      return
    }
    try {
      if (kind === 'logo') {
        await uploadLogo.mutateAsync(file)
        toast.success('Логотип загружен')
      } else {
        await uploadFavicon.mutateAsync(file)
        toast.success('Favicon загружен')
      }
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось загрузить файл'))
    }
  }

  const handleRemove = async (kind: 'logo' | 'favicon'): Promise<void> => {
    try {
      if (kind === 'logo') {
        await removeLogo.mutateAsync()
        toast.success('Логотип удалён')
      } else {
        await removeFavicon.mutateAsync()
        toast.success('Favicon удалён')
      }
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось удалить файл'))
    }
  }

  const renderUploadBlock = (
    kind: 'logo' | 'favicon',
    previewUrl: string | null,
    isPending: boolean,
    tone: LogoTone | undefined,
  ): JSX.Element => {
    const isLogo = kind === 'logo'
    const inputRef = isLogo ? logoInputRef : faviconInputRef
    const uploadPending = isLogo ? uploadLogo.isPending : uploadFavicon.isPending
    const removePending = isLogo ? removeLogo.isPending : removeFavicon.isPending
    return (
      <div className="flex items-center gap-4">
        <div
          className={cn(
            'flex h-20 w-20 shrink-0 items-center justify-center overflow-hidden rounded-md border',
            previewBackgroundClass(tone),
          )}
        >
          {isPending ? (
            <Spinner />
          ) : previewUrl ? (
            <img
              src={previewUrl}
              alt={isLogo ? 'Текущий логотип' : 'Текущий favicon'}
              className="h-full w-full object-contain"
            />
          ) : (
            <ImagePlus className="h-6 w-6 text-muted-foreground" aria-hidden="true" />
          )}
        </div>
        {canManage ? (
          <div className="flex flex-wrap items-center gap-2">
            <input
              ref={inputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(event) => {
                void handleUpload(event.target.files?.[0], kind)
                event.target.value = ''
              }}
            />
            <Button
              type="button"
              variant="outline"
              disabled={uploadPending}
              onClick={() => inputRef.current?.click()}
            >
              <Upload className="h-4 w-4" />
              {uploadPending ? 'Загрузка...' : isLogo ? 'Загрузить логотип' : 'Загрузить favicon'}
            </Button>
            {previewUrl ? (
              <Button
                type="button"
                variant="ghost"
                disabled={removePending}
                onClick={() => void handleRemove(kind)}
              >
                <X className="h-4 w-4" />
                Удалить
              </Button>
            ) : null}
          </div>
        ) : null}
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Логотип и favicon сайта</CardTitle>
          <CardDescription>
            Логотип отображается в шапке, favicon — на вкладке браузера. Поддерживаются изображения
            (PNG, JPEG, SVG).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            <div>
              <p className="mb-2 text-sm font-medium">Логотип</p>
              {renderUploadBlock('logo', logoUrl, hasLogo && logoQuery.isPending, logoTone)}
              <div className="mt-3 flex items-center gap-2">
                <Switch
                  id="logo-backdrop"
                  checked={appearance?.logo_backdrop ?? true}
                  disabled={!canManage || updateAppearance.isPending}
                  onCheckedChange={(checked) => void handleToggleBackdrop(checked)}
                />
                <Label htmlFor="logo-backdrop" className="cursor-pointer text-sm">
                  Подложка для логотипа
                </Label>
              </div>
            </div>
            <div>
              <p className="mb-2 text-sm font-medium">Favicon (значок вкладки)</p>
              {renderUploadBlock(
                'favicon',
                faviconUrl,
                hasFavicon && faviconQuery.isPending,
                faviconTone,
              )}
            </div>
          </div>
          {uploadError ? <p className="text-sm text-destructive">{uploadError}</p> : null}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Название сайта</CardTitle>
          <CardDescription>
            Отображается в шапке сайта и в заголовке вкладки браузера.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form
            className="flex flex-col gap-2 sm:flex-row sm:items-start"
            onSubmit={(event) => {
              event.preventDefault()
              void handleSaveSiteName()
            }}
            noValidate
          >
            <div className="flex-1">
              <Label htmlFor="site-name" className="sr-only">
                Название сайта
              </Label>
              <Input
                id="site-name"
                placeholder="Work Program Creator"
                value={effectiveSiteName}
                disabled={!canManage || updateAppearance.isPending}
                onChange={(event) => setSiteName(event.target.value)}
              />
              <FormError message={siteNameError} />
            </div>
            {canManage ? (
              <Button type="submit" disabled={updateAppearance.isPending}>
                {updateAppearance.isPending ? 'Сохранение...' : 'Сохранить'}
              </Button>
            ) : null}
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Цветовая палитра сайта</CardTitle>
          <CardDescription>
            Тема по умолчанию для всех пользователей; личную тему каждый может выбрать в блоке
            «Личная тема».
          </CardDescription>
        </CardHeader>
        <CardContent>
          {appearanceQuery.isPending ? <Spinner label="Загружаем настройки..." /> : null}
          <div className="flex flex-wrap gap-3" role="radiogroup" aria-label="Цветовая палитра">
            {THEME_PRESETS.map((preset) => {
              const selected = appearance?.theme === preset.name
              const color = preset.vars['--primary']
              return (
                <button
                  key={preset.name}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  disabled={!canManage || updateAppearance.isPending}
                  onClick={() => handleSelectTheme(preset.name)}
                  className={cn(
                    'flex w-40 flex-col items-center gap-2 rounded-md border p-3 transition-colors',
                    selected ? 'border-primary ring-2 ring-primary/40' : 'hover:bg-accent',
                    !canManage ? 'cursor-not-allowed opacity-60' : 'cursor-pointer',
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
        </CardContent>
      </Card>
    </div>
  )
}
