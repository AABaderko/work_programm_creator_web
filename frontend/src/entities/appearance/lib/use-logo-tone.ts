import { useEffect, useState } from 'react'
import { computeImageTone, type LogoTone } from '@/entities/appearance/lib/logo-luminance'

/** Тон логотипа по его object-URL; undefined — ещё считается. */
export function useLogoTone(objectUrl: string | undefined): LogoTone | undefined {
  const [tone, setTone] = useState<LogoTone | undefined>(undefined)

  useEffect(() => {
    setTone(undefined)
    if (!objectUrl) return undefined
    let cancelled = false
    computeImageTone(objectUrl).then((result) => {
      if (!cancelled) setTone(result)
    })
    return () => {
      cancelled = true
    }
  }, [objectUrl])

  return tone
}
