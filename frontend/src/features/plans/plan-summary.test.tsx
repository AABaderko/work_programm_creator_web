import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import { PlanSummary } from '@/features/plans/plan-summary'

const plan: EducationalPlan = {
  id: 'plan-1',
  file_name: '000группа 956_название.osf',
  file_id: 'file-1',
  group_name: '956',
  spec_code: '09.02.06',
  spec_name: 'Сетевое и системное администрирование',
  fgos_version: '4',
  document_type: 'спо',
  program_kind: 'специальность',
  ed_form: 'очная',
  year_begin: 2026,
  mandatory_diff_credits: true,
  fgos_number: '519',
  fgos_date: '2023-07-10T00:00:00Z',
  ratif_number: '4',
  ratif_date: '2026-05-25T00:00:00Z',
  ratif_name: 'Педагогического Совета',
  uploaded_at: '2026-11-25T04:56:00Z',
  changed_at: '2026-06-16T16:52:00Z',
}

function renderSummary(): ReturnType<typeof render> {
  return render(
    <MemoryRouter>
      <PlanSummary plan={plan} />
    </MemoryRouter>,
  )
}

describe('PlanSummary', () => {
  it('показывает шифр и название специальности в заголовке без имени файла', () => {
    renderSummary()

    const heading = screen.getByRole('heading', { level: 1 })
    expect(heading).toHaveTextContent('09.02.06')
    expect(heading).toHaveTextContent('Сетевое и системное администрирование')
    expect(heading.textContent).not.toContain(plan.file_name)
    expect(screen.queryByText(`${plan.spec_code} · ${plan.file_name}`)).toBeNull()
  })

  it('распределяет метаданные по четырём группам без дублирования шифра', () => {
    const { container } = renderSummary()

    expect(screen.queryByText('Шифр')).toBeNull()
    expect(Array.from(container.querySelectorAll('dt')).map((item) => item.textContent)).toEqual([
      'Группа',
      'Год начала',
      'Номер приказа',
      'Дата',
      'План одобрен на заседании',
      'Номер протокола',
      'Дата протокола',
      'Дата создания',
      'Дата изменения',
    ])
  })

  it('выделяет группы ФГОС и «Утверждение» фоном и жирным заголовком', () => {
    renderSummary()

    for (const title of ['ФГОС', 'Утверждение']) {
      const heading = screen.getByRole('heading', { name: title })
      expect(heading.parentElement).toHaveClass('bg-muted')
      expect(heading).toHaveClass('font-bold')
    }
  })

  it('выводит подпись и значение в строку на десктопе и в столбец на мобильных', () => {
    renderSummary()

    const row = screen.getByText('Группа').parentElement
    expect(row).toHaveClass('sm:flex', 'space-y-1')
    expect(row).not.toHaveClass('sm:justify-between')
  })

  it('оформляет данные о группе той же рамкой и отступами, но без выделения фоном', () => {
    renderSummary()

    const groupBox = screen.getByText('Группа').closest('dl')?.parentElement
    expect(groupBox).toHaveClass('rounded-lg', 'border', 'p-2', 'sm:p-4', 'w-full', 'sm:flex-1')
    expect(groupBox?.parentElement).toHaveClass('sm:flex-row')
    expect(groupBox).not.toHaveClass('bg-muted')
    expect(screen.getByRole('heading', { name: 'Учебный план' })).toHaveClass('font-bold')
    expect(screen.getByRole('heading', { name: 'ФГОС' }).parentElement).toHaveClass('bg-muted')
  })

  it('размещает ФГОС и «Утверждение» в одном ряду справа от данных о группе', () => {
    renderSummary()

    const fgos = screen.getByRole('heading', { name: 'ФГОС' }).parentElement
    const ratification = screen.getByRole('heading', { name: 'Утверждение' }).parentElement
    const rightSide = fgos?.parentElement
    expect(rightSide).toBe(ratification?.parentElement)
    expect(rightSide).toHaveClass('justify-end')
    expect(rightSide?.previousElementSibling).toContainElement(screen.getByText('Группа'))
    expect(rightSide?.previousElementSibling).toContainElement(screen.getByText('Год начала'))
  })

  it('размещает даты создания и изменения одной строкой внизу', () => {
    renderSummary()

    const created = screen.getByText('Дата создания')
    const changed = screen.getByText('Дата изменения')
    const datesRow = created.closest('dl')
    expect(datesRow).toBe(changed.closest('dl'))
    expect(datesRow).toHaveClass('flex')
    expect(datesRow?.previousElementSibling).toContainElement(screen.getByText('ФГОС'))
  })

  it('форматирует даты из API и не разносит подпись со значением', () => {
    renderSummary()

    expect(screen.getByText('10.07.2023')).toBeInTheDocument()
    expect(screen.getByText('25.05.2026')).toBeInTheDocument()
    expect(screen.getByText('04:56 25.11.2026')).toBeInTheDocument()
    expect(screen.getByText('16:52 16.06.2026')).toBeInTheDocument()

    const createdRow = screen.getByText('Дата создания').parentElement
    expect(createdRow).toHaveClass('sm:gap-2')
    expect(createdRow).not.toHaveClass('sm:justify-between')
    expect(createdRow?.parentElement).toHaveClass('gap-x-4')
  })
})
