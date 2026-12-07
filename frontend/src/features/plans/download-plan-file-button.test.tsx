import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { toast } from 'sonner'
import { educationalPlanApi } from '@/entities/educationalPlan/api'
import { DownloadPlanFileButton } from '@/features/plans/download-plan-file-button'
import { downloadBlob } from '@/shared/lib/download-file'

vi.mock('@/entities/educationalPlan/api', () => ({
  educationalPlanApi: { downloadFile: vi.fn() },
}))
vi.mock('@/shared/lib/download-file', () => ({ downloadBlob: vi.fn() }))
vi.mock('sonner', () => ({ toast: { error: vi.fn() } }))

describe('DownloadPlanFileButton', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('скачивает файл плана с именем из карточки', async () => {
    const content = new Blob(['plan'], { type: 'application/xml' })
    vi.mocked(educationalPlanApi.downloadFile).mockResolvedValue(content)

    render(<DownloadPlanFileButton planId="plan-1" fileName="plan.osf" />)
    fireEvent.click(screen.getByRole('button', { name: 'Скачать plan.osf' }))

    await waitFor(() => {
      expect(educationalPlanApi.downloadFile).toHaveBeenCalledWith('plan-1')
      expect(downloadBlob).toHaveBeenCalledWith(content, 'plan.osf')
    })
  })

  it('показывает ошибку, если файл не удалось скачать', async () => {
    vi.mocked(educationalPlanApi.downloadFile).mockRejectedValue(new Error('Ошибка сети'))

    render(<DownloadPlanFileButton planId="plan-1" fileName="plan.osf" />)
    fireEvent.click(screen.getByRole('button', { name: 'Скачать plan.osf' }))

    await waitFor(() => {
      expect(downloadBlob).not.toHaveBeenCalled()
      expect(toast.error).toHaveBeenCalled()
    })
  })
})
