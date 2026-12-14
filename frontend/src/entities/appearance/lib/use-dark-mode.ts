import { useEffect, useState } from 'react'
import { useUserAppearanceQuery } from '@/entities/appearance/hooks'
import {
  prefersDarkScheme,
  resolveDarkMode,
  watchSystemDark,
} from '@/entities/appearance/lib/theme-mode'

/** Включена ли сейчас тёмная тема: личный режим пользователя приоритетнее системного. */
export function useDarkMode(): boolean {
  const userAppearanceQuery = useUserAppearanceQuery()
  const mode = userAppearanceQuery.data?.mode ?? 'system'
  const [systemDark, setSystemDark] = useState<boolean>(() => prefersDarkScheme())

  useEffect(() => watchSystemDark(setSystemDark), [])

  return resolveDarkMode(mode, systemDark)
}
