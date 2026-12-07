import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { toast } from 'sonner'
import { workProgramApi } from '@/entities/workProgram/api'
import { DownloadWorkProgramFileButton } from '@/features/workProgram/download-work-program-file-button'
import { downloadBlob } from '@/shared/lib/download-file'

vi.mock('@/entities/workProgram/api', () => ({
  workProgramApi: { downloadFile: vi.fn() },
}))
vi.mock('@/shared/lib/download-file', () => ({ downloadBlob: vi.fn() }))
vi.mock('sonner', () => ({ toast: { error: vi.fn() } }))

describe('DownloadWorkProgramFileButton', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // jsdom не реализует blob-URL — подменяем для проверки открытия вкладки.
    Object.defineProperty(URL, 'createObjectURL', {
      configurable: true,
      writable: true,
      value: vi.fn(() => 'blob:preview-url'),
    })
    Object.defineProperty(URL, 'revokeObjectURL', {
      configurable: true,
      writable: true,
      value: vi.fn(),
    })
  })

  it('скачивает файл рабочей программы нужного формата', async () => {
    const content = new Blob(['pdf'], { type: 'application/pdf' })
    vi.mocked(workProgramApi.downloadFile).mockResolvedValue(content)

    render(<DownloadWorkProgramFileButton workProgramId="wp-1" kind="pdf" fileName="program.pdf" />)
    fireEvent.click(screen.getByRole('button', { name: 'Скачать PDF рабочей программы' }))

    await waitFor(() => {
      expect(workProgramApi.downloadFile).toHaveBeenCalledWith('wp-1', 'pdf')
      expect(downloadBlob).toHaveBeenCalledWith(content, 'program.pdf')
    })
  })

  it('показывает ошибку, если файл не удалось скачать', async () => {
    vi.mocked(workProgramApi.downloadFile).mockRejectedValue(new Error('Ошибка сети'))

    render(
      <DownloadWorkProgramFileButton workProgramId="wp-1" kind="docx" fileName="program.docx" />,
    )
    fireEvent.click(screen.getByRole('button', { name: 'Скачать DOCX рабочей программы' }))

    await waitFor(() => {
      expect(downloadBlob).not.toHaveBeenCalled()
      expect(toast.error).toHaveBeenCalled()
    })
  })

  it('открывает PDF в новой вкладке без скачивания', async () => {
    const createObjectURL = vi.fn(() => 'blob:preview-url')
    URL.createObjectURL = createObjectURL
    URL.revokeObjectURL = vi.fn()
    const fakeTab = { close: vi.fn(), location: { href: '' } }
    vi.spyOn(window, 'open').mockReturnValue(fakeTab as unknown as Window)
    const content = new Blob(['pdf'], { type: 'application/pdf' })
    vi.mocked(workProgramApi.downloadFile).mockResolvedValue(content)

    render(<DownloadWorkProgramFileButton workProgramId="wp-1" kind="pdf" fileName="program.pdf" />)

    fireEvent.click(screen.getByRole('button', { name: 'Просмотреть PDF рабочей программы' }))

    await waitFor(() => {
      expect(workProgramApi.downloadFile).toHaveBeenCalledWith('wp-1', 'pdf')
      expect(fakeTab.location.href).toBe('blob:preview-url')
    })
    expect(downloadBlob).not.toHaveBeenCalled()
  })

  it('показывает ошибку и закрывает вкладку, если просмотр не удался', async () => {
    const fakeTab = { close: vi.fn(), location: { href: '' } }
    vi.spyOn(window, 'open').mockReturnValue(fakeTab as unknown as Window)
    vi.mocked(workProgramApi.downloadFile).mockRejectedValueOnce(new Error('boom'))

    render(<DownloadWorkProgramFileButton workProgramId="wp-1" kind="pdf" fileName="program.pdf" />)
    fireEvent.click(screen.getByRole('button', { name: 'Просмотреть PDF рабочей программы' }))

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalled()
      expect(fakeTab.close).toHaveBeenCalled()
    })
  })

  it('не показывает кнопку просмотра для DOCX и размещает просмотр после PDF', () => {
    const { rerender } = render(
      <DownloadWorkProgramFileButton workProgramId="wp-1" kind="docx" fileName="program.docx" />,
    )
    expect(screen.queryByRole('button', { name: /Просмотреть/ })).not.toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Скачать DOCX рабочей программы' }),
    ).toBeInTheDocument()

    rerender(
      <DownloadWorkProgramFileButton workProgramId="wp-1" kind="pdf" fileName="program.pdf" />,
    )
    const download = screen.getByRole('button', { name: 'Скачать PDF рабочей программы' })
    const preview = screen.getByRole('button', { name: 'Просмотреть PDF рабочей программы' })
    expect(
      download.compareDocumentPosition(preview) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy()
  })
})
