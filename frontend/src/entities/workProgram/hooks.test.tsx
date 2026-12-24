import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import type { WorkProgramDetail } from '@/entities/workProgram/types'
import { describe, expect, it, vi } from 'vitest'

const {
  listMock,
  getMock,
  createMock,
  updateMock,
  advanceMock,
  generateMock,
  availableMock,
  samplesMock,
  uploadSampleMock,
  downloadFileMock,
  practicalSettingsMock,
  updatePracticalSettingsMock,
  removeMock,
} = vi.hoisted(() => ({
  listMock: vi.fn(),
  getMock: vi.fn(),
  createMock: vi.fn(),
  updateMock: vi.fn(),
  advanceMock: vi.fn(),
  generateMock: vi.fn(),
  availableMock: vi.fn(),
  samplesMock: vi.fn(),
  uploadSampleMock: vi.fn(),
  downloadFileMock: vi.fn(),
  practicalSettingsMock: vi.fn(),
  updatePracticalSettingsMock: vi.fn(),
  removeMock: vi.fn(),
}))

vi.mock('@/entities/workProgram/api', () => ({
  workProgramApi: {
    list: listMock,
    get: getMock,
    create: createMock,
    update: updateMock,
    advance: advanceMock,
    generate: generateMock,
    availableDisciplines: availableMock,
    listSamples: samplesMock,
    uploadSample: uploadSampleMock,
    downloadFile: downloadFileMock,
    getPracticalSettings: practicalSettingsMock,
    updatePracticalSettings: updatePracticalSettingsMock,
    remove: removeMock,
  },
}))

import {
  useAdvanceWorkProgramMutation,
  useCreateWorkProgramMutation,
  useDeleteWorkProgramMutation,
  useGenerateWorkProgramMutation,
  usePracticalSettingsQuery,
  useUpdatePracticalSettingsMutation,
  useUpdateWorkProgramMutation,
  useUploadWorkProgramSampleMutation,
  useWorkProgramQuery,
  useWorkProgramSamplesQuery,
  useWorkProgramsQuery,
} from '@/entities/workProgram/hooks'

const workProgram: WorkProgramDetail = {
  id: 'wp-1',
  plan_id: 'plan-1',
  discipline_id: 'disc-1',
  created_by_id: 'user-1',
  created_by_name: 'Иванов Иван',
  year_begin: 2026,
  group_name: '956',
  spec_code: '09.02.06',
  spec_name: 'Сетевое и системное администрирование',
  discipline_index: 'ОП.01',
  discipline_name: 'Русский язык',
  current_step: 3,
  is_completed: false,
  verified: true,
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-02T10:00:00Z',
  has_docx: false,
  has_pdf: false,
  docx_file_name: null,
  pdf_file_name: null,
  sample_program: null,
  hours: {
    total_max: 84,
    practice_total: 20,
    practical_components: ['practice'],
    attestation_type: null,
    attestation_type_locked: false,
    mandatory_diff_credits: false,
    attestation_rows: [],
    rows: [{ key: 'practice', label: 'Практика', hours: 20 }],
  },
  competency_rows: [],
  sections: [],
  auditorium_ids: [],
  editions: [],
  assessment_rows: [],
  responsible: [],
  competencies: [],
  discipline_total_hours: 84,
  discipline_semester_numbers: [],
  discipline_semesters: [],
  validation_errors: [],
  generation_errors: [],
  samples_processing: false,
}

function createWrapper(queryClient: QueryClient) {
  return function Wrapper({ children }: { children: ReactNode }): JSX.Element {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  }
}

describe('workProgram hooks', () => {
  it('returns a list of created work programs', async () => {
    listMock.mockResolvedValueOnce({ items: [workProgram], total: 1 })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { result } = renderHook(() => useWorkProgramsQuery({ only_own: true }), {
      wrapper: createWrapper(queryClient),
    })

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data?.total).toBe(1)
    expect(result.current.data?.items[0]?.discipline_name).toBe('Русский язык')
    expect(listMock).toHaveBeenCalledWith({ only_own: true })
  })

  it('loads a single work program by id', async () => {
    getMock.mockResolvedValueOnce(workProgram)
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { result } = renderHook(() => useWorkProgramQuery('wp-1'), {
      wrapper: createWrapper(queryClient),
    })

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data?.id).toBe('wp-1')
    expect(getMock).toHaveBeenCalledWith('wp-1')
  })

  it('creates a draft and invalidates the list', async () => {
    createMock.mockResolvedValueOnce(workProgram)
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries')
    const { result } = renderHook(() => useCreateWorkProgramMutation(), {
      wrapper: createWrapper(queryClient),
    })

    await result.current.mutateAsync({
      plan_id: 'plan-1',
      discipline_id: 'disc-1',
    })

    expect(createMock).toHaveBeenCalledWith({
      plan_id: 'plan-1',
      discipline_id: 'disc-1',
    })
    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['work-programs'] })
  })

  it('deletes a work program and invalidates the list', async () => {
    removeMock.mockResolvedValueOnce(undefined)
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries')
    const { result } = renderHook(() => useDeleteWorkProgramMutation(), {
      wrapper: createWrapper(queryClient),
    })

    await result.current.mutateAsync('wp-1')

    expect(removeMock).toHaveBeenCalledWith('wp-1')
    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['work-programs'] })
  })

  it('updates a step and keeps the detail cache fresh', async () => {
    updateMock.mockResolvedValueOnce({ ...workProgram, verified: true })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const setDataSpy = vi.spyOn(queryClient, 'setQueryData')
    const { result } = renderHook(() => useUpdateWorkProgramMutation('wp-1'), {
      wrapper: createWrapper(queryClient),
    })

    await result.current.mutateAsync({ group_name: '956' })

    expect(updateMock).toHaveBeenCalledWith('wp-1', { group_name: '956' })
    expect(setDataSpy).toHaveBeenCalledWith(
      ['work-programs', 'detail', 'wp-1'],
      expect.objectContaining({ id: 'wp-1' }),
    )
  })

  it('advances a step and generates files', async () => {
    advanceMock.mockResolvedValueOnce({ ...workProgram, current_step: 4 })
    generateMock.mockResolvedValueOnce({ ...workProgram, is_completed: true })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const advance = renderHook(() => useAdvanceWorkProgramMutation('wp-1'), {
      wrapper: createWrapper(queryClient),
    })
    await advance.result.current.mutateAsync(3)
    expect(advanceMock).toHaveBeenCalledWith('wp-1', 3)

    const generate = renderHook(() => useGenerateWorkProgramMutation('wp-1'), {
      wrapper: createWrapper(queryClient),
    })
    await generate.result.current.mutateAsync()
    expect(generateMock).toHaveBeenCalledWith('wp-1')
  })

  it('loads samples and uploads a file', async () => {
    samplesMock.mockResolvedValueOnce({ items: [], total: 0 })
    uploadSampleMock.mockResolvedValueOnce({
      id: 'sample-1',
      discipline_code: 'ОП.01',
      discipline_name: 'Русский язык',
      file_name: 'sample.docx',
      preview_file_name: 'sample.pdf',
      has_preview_pdf: true,
      created_by_name: 'Иванов Иван',
      created_at: '2026-12-02T10:00:00Z',
    })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const samples = renderHook(() => useWorkProgramSamplesQuery('wp-1'), {
      wrapper: createWrapper(queryClient),
    })
    await waitFor(() => expect(samples.result.current.isSuccess).toBe(true))
    expect(samplesMock).toHaveBeenCalledWith('wp-1', undefined)

    const file = new File(['data'], 'sample.docx')
    const upload = renderHook(() => useUploadWorkProgramSampleMutation('wp-1'), {
      wrapper: createWrapper(queryClient),
    })
    await upload.result.current.mutateAsync(file)
    expect(uploadSampleMock).toHaveBeenCalledWith('wp-1', file)
  })

  it('загружает и сохраняет настройки практической подготовки', async () => {
    practicalSettingsMock.mockResolvedValueOnce({
      practical_components: ['practice', 'lab'],
      updated_at: null,
    })
    updatePracticalSettingsMock.mockResolvedValueOnce({
      practical_components: ['practice'],
      updated_at: '2026-12-02T10:00:00Z',
    })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const settings = renderHook(() => usePracticalSettingsQuery(), {
      wrapper: createWrapper(queryClient),
    })
    await waitFor(() => expect(settings.result.current.isSuccess).toBe(true))
    expect(settings.result.current.data?.practical_components).toEqual(['practice', 'lab'])
    expect(practicalSettingsMock).toHaveBeenCalled()

    const update = renderHook(() => useUpdatePracticalSettingsMutation(), {
      wrapper: createWrapper(queryClient),
    })
    await update.result.current.mutateAsync(['practice'])
    expect(updatePracticalSettingsMock).toHaveBeenCalledWith(['practice'])
  })
})
