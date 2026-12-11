import { apiClient } from '@/api/client'
import type {
  AvailableDiscipline,
  CreateWorkProgramRequest,
  PracticalComponent,
  PracticalSettings,
  SampleContentFull,
  SampleProgram,
  SampleProgramListResponse,
  SampleProgramQuery,
  UpdateWorkProgramRequest,
  ValidationResponse,
  WorkProgram,
  WorkProgramDetail,
  WorkProgramFileKind,
  WorkProgramListResponse,
  WorkProgramQuery,
} from '@/entities/workProgram/types'

export const workProgramApi = {
  list: async (params: WorkProgramQuery = {}): Promise<WorkProgramListResponse> =>
    (await apiClient.get<WorkProgramListResponse>('/work-programs', { params })).data,

  get: async (workProgramId: string): Promise<WorkProgramDetail> =>
    (await apiClient.get<WorkProgramDetail>(`/work-programs/${workProgramId}`)).data,

  create: async (payload: CreateWorkProgramRequest): Promise<WorkProgramDetail> =>
    (await apiClient.post<WorkProgramDetail>('/work-programs', payload)).data,

  update: async (
    workProgramId: string,
    payload: UpdateWorkProgramRequest,
  ): Promise<WorkProgramDetail> =>
    (await apiClient.patch<WorkProgramDetail>(`/work-programs/${workProgramId}`, payload)).data,

  advance: async (workProgramId: string, step: number): Promise<WorkProgramDetail> =>
    (
      await apiClient.post<WorkProgramDetail>(`/work-programs/${workProgramId}/advance`, {
        step,
      })
    ).data,

  validate: async (workProgramId: string): Promise<ValidationResponse> =>
    (await apiClient.get<ValidationResponse>(`/work-programs/${workProgramId}/validation`)).data,

  generate: async (workProgramId: string): Promise<WorkProgram> =>
    (await apiClient.post<WorkProgram>(`/work-programs/${workProgramId}/generate`)).data,

  remove: async (workProgramId: string): Promise<void> => {
    await apiClient.delete(`/work-programs/${workProgramId}`)
  },

  availableDisciplines: async (planId: string): Promise<AvailableDiscipline[]> =>
    (
      await apiClient.get<AvailableDiscipline[]>('/work-programs/available-disciplines', {
        params: { plan_id: planId },
      })
    ).data,

  getPracticalSettings: async (): Promise<PracticalSettings> =>
    (await apiClient.get<PracticalSettings>('/work-programs/settings/practical')).data,

  updatePracticalSettings: async (components: PracticalComponent[]): Promise<PracticalSettings> =>
    (
      await apiClient.put<PracticalSettings>('/work-programs/settings/practical', {
        practical_components: components,
      })
    ).data,

  listSamples: async (workProgramId: string, search?: string): Promise<SampleProgramListResponse> =>
    (
      await apiClient.get<SampleProgramListResponse>(`/work-programs/${workProgramId}/samples`, {
        params: { search: search || undefined },
      })
    ).data,
  // Все примерные программы (страница «Примерные рабочие программы»).
  listAllSamples: async (params: SampleProgramQuery = {}): Promise<SampleProgramListResponse> =>
    (
      await apiClient.get<SampleProgramListResponse>('/work-programs/samples', {
        params: {
          search: params.search || undefined,
          skip: params.skip,
          limit: params.limit,
        },
      })
    ).data,
  getSampleContent: async (contentId: string): Promise<SampleContentFull> =>
    (await apiClient.get<SampleContentFull>(`/work-programs/samples/contents/${contentId}`)).data,
  deleteSample: async (sampleId: string): Promise<void> => {
    await apiClient.delete(`/work-programs/samples/${sampleId}`)
  },

  uploadSample: async (workProgramId: string, file: File): Promise<SampleProgram> => {
    const formData = new FormData()
    formData.append('file', file)
    return (
      await apiClient.post<SampleProgram>(`/work-programs/${workProgramId}/samples`, formData)
    ).data
  },

  downloadFile: async (workProgramId: string, kind: WorkProgramFileKind): Promise<Blob> =>
    (
      await apiClient.get<Blob>(`/work-programs/${workProgramId}/${kind}`, {
        responseType: 'blob',
      })
    ).data,

  downloadSample: async (sampleId: string, kind: 'file' | 'preview'): Promise<Blob> =>
    (
      await apiClient.get<Blob>(`/work-programs/samples/${sampleId}/${kind}`, {
        responseType: 'blob',
      })
    ).data,
  applySampleContent: async (
    workProgramId: string,
    contentId: string,
  ): Promise<WorkProgramDetail> =>
    (
      await apiClient.post<WorkProgramDetail>(
        `/work-programs/${workProgramId}/samples/contents/${contentId}/apply`,
      )
    ).data,
}
