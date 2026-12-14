import { describe, expect, it } from 'vitest'
import { pixelLuminance, toneFromPixels } from '@/entities/appearance/lib/logo-luminance'

/** RGBA-данные из массива [r, g, b, a] пикселей. */
function pixels(...items: Array<[number, number, number, number]>): Uint8ClampedArray {
  return new Uint8ClampedArray(items.flat())
}

describe('pixelLuminance', () => {
  it('считает яркость с учётом прозрачности', () => {
    expect(pixelLuminance(255, 255, 255, 255)).toBeCloseTo(1)
    expect(pixelLuminance(0, 0, 0, 255)).toBeCloseTo(0)
    expect(pixelLuminance(255, 255, 255, 128)).toBeCloseTo(0.5, 1)
  })
})

describe('toneFromPixels', () => {
  it('чёрный логотип — тёмный', () => {
    expect(toneFromPixels(pixels([0, 0, 0, 255], [10, 10, 10, 255]))).toBe('dark')
  })

  it('белый логотип — светлый', () => {
    expect(toneFromPixels(pixels([255, 255, 255, 255], [240, 240, 240, 255]))).toBe('light')
  })

  it('серый логотип — смешанный, фильтр не применяется', () => {
    expect(toneFromPixels(pixels([128, 128, 128, 255], [130, 130, 130, 255]))).toBe('mixed')
  })

  it('прозрачные пиксели не учитываются', () => {
    // Полупрозрачное чёрное изображение: ярких пикселей нет, тон — тёмный.
    expect(toneFromPixels(pixels([0, 0, 0, 255], [0, 0, 0, 10], [0, 0, 0, 0]))).toBe('dark')
  })

  it('полностью прозрачное изображение — смешанный', () => {
    expect(toneFromPixels(pixels([0, 0, 0, 0], [255, 255, 255, 0]))).toBe('mixed')
  })

  it('пустые данные — смешанный', () => {
    expect(toneFromPixels(new Uint8ClampedArray())).toBe('mixed')
  })
})
