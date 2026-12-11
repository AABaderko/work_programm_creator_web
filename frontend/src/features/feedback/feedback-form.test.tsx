import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { buildFeedbackDefaults } from '@/features/feedback/lib/feedback-context'
import { FeedbackForm } from '@/features/feedback/feedback-form'
import { clearPageError, recordPageError } from '@/shared/lib/page-error'

const onSubmit = vi.fn()

describe('автоформа обратной связи', () => {
  beforeEach(() => {
    clearPageError()
    onSubmit.mockReset()
    onSubmit.mockResolvedValue(undefined)
  })

  it('подставляет адрес страницы и тип «вопрос» без ошибки', () => {
    const defaults = buildFeedbackDefaults()

    expect(defaults.page_url).toBe(
      `${window.location.pathname}${window.location.search}${window.location.hash}`,
    )
    expect(defaults.type).toBe('question')
    expect(defaults.error_details).toBe('')
  })

  it('подставляет текст ошибки и переключает тип на «ошибка»', () => {
    recordPageError(new TypeError('Cannot read properties of undefined'))

    const defaults = buildFeedbackDefaults()

    expect(defaults.type).toBe('error')
    expect(defaults.error_details).toContain('Cannot read properties of undefined')
  })

  it('отправляет введённое сообщение вместе со страницей', async () => {
    const defaults = buildFeedbackDefaults()
    render(
      <FeedbackForm
        defaultValues={defaults}
        isSubmitting={false}
        submitLabel="Отправить"
        onCancel={vi.fn()}
        onSubmit={onSubmit}
      />,
    )

    fireEvent.change(screen.getByLabelText('Сообщение'), {
      target: { value: 'Не сохраняется тема занятия, помогите пожалуйста' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Отправить' }))

    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          message: 'Не сохраняется тема занятия, помогите пожалуйста',
          page_url: defaults.page_url,
        }),
        expect.anything(),
      ),
    )
  })

  it('не отправляет слишком короткое сообщение', async () => {
    render(
      <FeedbackForm
        defaultValues={buildFeedbackDefaults()}
        isSubmitting={false}
        submitLabel="Отправить"
        onCancel={vi.fn()}
        onSubmit={onSubmit}
      />,
    )

    fireEvent.change(screen.getByLabelText('Сообщение'), { target: { value: 'мало' } })
    fireEvent.click(screen.getByRole('button', { name: 'Отправить' }))

    await waitFor(() =>
      expect(screen.getByText('Опишите обращение подробнее (минимум 10 символов)')).toBeVisible(),
    )
    expect(onSubmit).not.toHaveBeenCalled()
  })
})
