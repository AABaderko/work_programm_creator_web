import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

vi.mock('@/features/plans/plan-upload-form', () => ({
  PlanUploadForm: () => <div data-testid="plan-upload-form" />,
}))

import { PlanUploadSection } from '@/features/plans/plan-upload-section'

describe('PlanUploadSection', () => {
  it('свёрнут по умолчанию и открывается по нажатию на заголовок', () => {
    render(<PlanUploadSection />)

    const toggle = screen.getByRole('button', { name: /Загрузить учебный план/ })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByTestId('plan-upload-form')).toBeNull()

    fireEvent.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByTestId('plan-upload-form')).toBeInTheDocument()

    fireEvent.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByTestId('plan-upload-form')).toBeNull()
  })
})
