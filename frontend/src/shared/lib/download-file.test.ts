import { downloadBlob } from '@/shared/lib/download-file'

describe('downloadBlob', () => {
  it('создаёт ссылку на Blob с заданным именем файла', () => {
    const content = new Blob(['plan'], { type: 'application/xml' })
    const createObjectURL = vi.fn<(blob: Blob) => string>().mockReturnValue('blob:test')
    const revokeObjectURL = vi.fn()
    vi.stubGlobal('URL', { ...URL, createObjectURL, revokeObjectURL })
    let link: HTMLAnchorElement | undefined
    const appendChild = vi.spyOn(document.body, 'appendChild').mockImplementation((node) => {
      link = node as HTMLAnchorElement
      return node
    })
    const click = vi.spyOn(HTMLElement.prototype, 'click').mockImplementation(() => undefined)

    try {
      downloadBlob(content, 'plan.osf')

      const downloaded = createObjectURL.mock.calls[0]?.[0]
      expect(downloaded).toBeInstanceOf(Blob)
      expect(downloaded).not.toBe(content)
      expect(downloaded?.type).toBe('application/octet-stream')
      expect(appendChild).toHaveBeenCalledOnce()
      expect(click).toHaveBeenCalledOnce()
      expect(link?.href).toBe('blob:test')
      expect(link?.download).toBe('plan.osf')
      expect(revokeObjectURL).not.toHaveBeenCalled()
    } finally {
      click.mockRestore()
      appendChild.mockRestore()
      vi.unstubAllGlobals()
    }
  })
})
