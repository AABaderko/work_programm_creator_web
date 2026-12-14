/** Тон логотипа по средней яркости непрозрачных пикселей. */
export type LogoTone = 'dark' | 'light' | 'mixed'

/** Порог «тёмного» логотипа: средняя яркость (0…1) ниже — тёмный. */
export const DARK_LUMINANCE_THRESHOLD = 0.45
/** Порог «светлого» логотипа: средняя яркость выше — светлый. */
export const LIGHT_LUMINANCE_THRESHOLD = 0.55

/** Яркость пикселя (0…1) по Rec. 709 с учётом прозрачности. */
export function pixelLuminance(r: number, g: number, b: number, a: number): number {
  return ((0.2126 * r + 0.7152 * g + 0.0722 * b) / 255) * (a / 255)
}

/** Тон по RGBA-данным canvas: прозрачные пиксели не учитываются.
 *  Полностью прозрачное изображение считается «смешанным» — фильтр не применяем. */
export function toneFromPixels(pixels: Uint8ClampedArray): LogoTone {
  if (pixels.length < 4) return 'mixed'
  let sum = 0
  let count = 0
  for (let offset = 0; offset + 3 < pixels.length; offset += 4) {
    const r = pixels[offset]
    const g = pixels[offset + 1]
    const b = pixels[offset + 2]
    const alpha = pixels[offset + 3]
    if (r === undefined || g === undefined || b === undefined || alpha === undefined) continue
    if (alpha < 25) continue
    sum += pixelLuminance(r, g, b, alpha)
    count += 1
  }
  if (count === 0) return 'mixed'
  const average = sum / count
  if (average < DARK_LUMINANCE_THRESHOLD) return 'dark'
  if (average > LIGHT_LUMINANCE_THRESHOLD) return 'light'
  return 'mixed'
}

/** Загружает изображение и вычисляет его тон; при ошибке возвращает «mixed» (без фильтра). */
export function computeImageTone(url: string): Promise<LogoTone> {
  return new Promise((resolve) => {
    const image = new Image()
    image.onload = () => {
      try {
        const maxSide = Math.max(image.naturalWidth, image.naturalHeight, 1)
        const scale = Math.min(1, 64 / maxSide)
        const width = Math.max(1, Math.round(image.naturalWidth * scale))
        const height = Math.max(1, Math.round(image.naturalHeight * scale))
        const canvas = document.createElement('canvas')
        canvas.width = width
        canvas.height = height
        const context = canvas.getContext('2d')
        if (!context) {
          resolve('mixed')
          return
        }
        context.drawImage(image, 0, 0, width, height)
        const pixels = context.getImageData(0, 0, width, height).data
        resolve(toneFromPixels(pixels))
      } catch {
        resolve('mixed')
      }
    }
    image.onerror = () => resolve('mixed')
    image.src = url
  })
}
