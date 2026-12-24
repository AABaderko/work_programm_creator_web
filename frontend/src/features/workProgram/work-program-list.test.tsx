import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import type { WorkProgram } from '@/entities/workProgram/types'
import { WorkProgramList } from '@/features/workProgram/work-program-list'

const { mutateAsyncMock } = vi.hoisted(() => ({
  mutateAsyncMock: vi.fn().mockResolvedValue(undefined),
}))

vi.mock('@/entities/workProgram/hooks', () => ({
  useDeleteWorkProgramMutation: () => ({ isPending: false, mutateAsync: mutateAsyncMock }),
}))

function program(overrides: Partial<WorkProgram>): WorkProgram {
  return {
    id: 'wp-1',
    plan_id: 'plan-1',
    discipline_id: 'disc-1',
    created_by_id: 'user-1',
    created_by_name: 'Автор Автор',
    year_begin: 2026,
    group_name: '956',
    spec_code: '09.02.06',
    spec_name: 'Сетевое и системное администрирование',
    discipline_index: 'ОП.01',
    discipline_name: 'История мира',
    current_step: 8,
    is_completed: true,
    verified: true,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-02T10:00:00Z',
    has_docx: false,
    has_pdf: false,
    docx_file_name: null,
    pdf_file_name: null,
    discipline_semester_numbers: [],
    ...overrides,
  }
}

describe('WorkProgramList', () => {
  it('группирует программы по году и плану, годы идут по убыванию', () => {
    render(
      <MemoryRouter>
        <WorkProgramList
          programs={[
            program({ id: 'wp-1', year_begin: 2026, discipline_name: 'История мира' }),
            program({
              id: 'wp-2',
              year_begin: 2026,
              group_name: '456',
              spec_code: '09.02.09',
              spec_name: 'Веб-разработка',
              discipline_name: 'Информатика',
            }),
            program({ id: 'wp-3', year_begin: 2025, discipline_name: 'История мира' }),
          ]}
          currentUserId={null}
          privileged={false}
        />
      </MemoryRouter>,
    )

    expect(screen.getByText('Год набора: 2025')).toBeInTheDocument()
    expect(screen.getByText('Год набора: 2026')).toBeInTheDocument()

    const year2025 = screen.getByRole('button', { name: /Год набора: 2025/ })
    const year2026 = screen.getByRole('button', { name: /Год набора: 2026/ })
    // По умолчанию открыт последний год — годы отсортированы по убыванию.
    expect(year2026).toHaveAttribute('aria-expanded', 'true')
    expect(year2025).toHaveAttribute('aria-expanded', 'false')

    // В открытом году первая группа планов раскрыта
    expect(
      screen.getByRole('button', {
        name: /Группа 456 • 09\.02\.09 Веб-разработка/,
      }),
    ).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByRole('link', { name: /Информатика/ })).toHaveAttribute(
      'href',
      '/work-programs/wp-2',
    )

    // В свернутом году содержимое не отображается
    expect(screen.queryByRole('link', { name: /История мира/ })).not.toBeInTheDocument()
  })

  it('раскрывает только один год и одну группу планов одновременно', () => {
    render(
      <MemoryRouter>
        <WorkProgramList
          programs={[
            program({ id: 'wp-1', year_begin: 2026, discipline_name: 'История мира' }),
            program({
              id: 'wp-2',
              year_begin: 2026,
              group_name: '456',
              spec_code: '09.02.09',
              spec_name: 'Веб-разработка',
              discipline_name: 'Информатика',
            }),
            program({ id: 'wp-3', year_begin: 2025, discipline_name: 'История мира' }),
          ]}
          currentUserId={null}
          privileged={false}
        />
      </MemoryRouter>,
    )

    // По умолчанию открыт последний год (2026)
    expect(screen.getByRole('button', { name: /Год набора: 2026/ })).toHaveAttribute(
      'aria-expanded',
      'true',
    )

    // Открываем 2025 — 2026 закрывается
    fireEvent.click(screen.getByRole('button', { name: /Год набора: 2025/ }))
    expect(screen.getByRole('button', { name: /Год набора: 2025/ })).toHaveAttribute(
      'aria-expanded',
      'true',
    )
    expect(screen.getByRole('button', { name: /Год набора: 2026/ })).toHaveAttribute(
      'aria-expanded',
      'false',
    )

    // В 2025 первая группа раскрыта по умолчанию
    const plan956 = screen.getByRole('button', {
      name: /Группа 956 • 09\.02\.06 Сетевое и системное администрирование/,
    })
    expect(plan956).toHaveAttribute('aria-expanded', 'true')

    // Возвращаемся в 2026 и переключаем группу — первая закрывается
    fireEvent.click(screen.getByRole('button', { name: /Год набора: 2026/ }))
    const plan456 = screen.getByRole('button', {
      name: /Группа 456 • 09\.02\.09 Веб-разработка/,
    })
    expect(plan456).toHaveAttribute('aria-expanded', 'true')
    fireEvent.click(
      screen.getByRole('button', {
        name: /Группа 956 • 09\.02\.06 Сетевое и системное администрирование/,
      }),
    )
    expect(
      screen.getByRole('button', {
        name: /Группа 956 • 09\.02\.06 Сетевое и системное администрирование/,
      }),
    ).toHaveAttribute('aria-expanded', 'true')
    expect(plan456).toHaveAttribute('aria-expanded', 'false')
  })

  it('показывает статус черновика и шаг программы', () => {
    render(
      <MemoryRouter>
        <WorkProgramList
          programs={[program({ is_completed: false, current_step: 3, has_docx: false })]}
          currentUserId={null}
          privileged={false}
        />
      </MemoryRouter>,
    )

    expect(screen.getByText('Черновик')).toBeInTheDocument()
    expect(screen.getByText('Шаг 3 из 8')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Продолжить/ })).toHaveAttribute(
      'href',
      '/work-programs/wp-1',
    )
  })

  it('показывает кнопку удаления только автору и привилегированным', () => {
    // Автор видит кнопку удаления своей программы
    const own = render(
      <MemoryRouter>
        <WorkProgramList programs={[program({})]} currentUserId="user-1" privileged={false} />
      </MemoryRouter>,
    )
    expect(screen.getByRole('button', { name: 'Удалить: История мира' })).toBeInTheDocument()
    own.unmount()

    // Чужую программу обычный пользователь удалить не может — кнопки нет
    const foreign = render(
      <MemoryRouter>
        <WorkProgramList programs={[program({})]} currentUserId="user-2" privileged={false} />
      </MemoryRouter>,
    )
    expect(screen.queryByRole('button', { name: 'Удалить: История мира' })).not.toBeInTheDocument()
    foreign.unmount()

    // Привилегированный пользователь видит кнопку у любой программы
    render(
      <MemoryRouter>
        <WorkProgramList programs={[program({})]} currentUserId="user-2" privileged={true} />
      </MemoryRouter>,
    )
    expect(screen.getByRole('button', { name: 'Удалить: История мира' })).toBeInTheDocument()
  })
})
