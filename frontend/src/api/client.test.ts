import type { AxiosAdapter, InternalAxiosRequestConfig } from 'axios'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { apiClient } from '@/api/client'
import { educationalPlanApi } from '@/entities/educationalPlan/api'

describe('apiClient', () => {
  const originalAdapter = apiClient.defaults.adapter
  let seen: InternalAxiosRequestConfig[]

  beforeEach(() => {
    seen = []
    const adapter: AxiosAdapter = async (config) => {
      seen.push(config)
      return { data: {}, status: 200, statusText: 'OK', headers: {}, config }
    }
    apiClient.defaults.adapter = adapter
  })

  afterEach(() => {
    apiClient.defaults.adapter = originalAdapter
  })

  it('lets the browser set the multipart boundary for FormData uploads', async () => {
    const file = new File(['<Document />'], 'plan.osf')
    await educationalPlanApi.import({ file })

    const config = seen[0]
    expect(config?.data).toBeInstanceOf(FormData)
    expect(config?.headers?.getContentType()).toBeFalsy()
  })

  it('still sends JSON for ordinary payloads', async () => {
    await apiClient.post('/educational-plans', { file_name: 'plan.osf' })

    const contentType = seen[0]?.headers?.['Content-Type'] ?? seen[0]?.headers?.['content-type']
    expect(String(contentType)).toContain('application/json')
  })

  it('запрашивает года начала учебных планов', async () => {
    const years = [2027, 2026]
    const adapter: AxiosAdapter = async (config) => {
      seen.push(config)
      return { data: years, status: 200, statusText: 'OK', headers: {}, config }
    }
    apiClient.defaults.adapter = adapter

    const result = await educationalPlanApi.years()

    expect(seen[0]?.url).toBe('/educational-plans/years')
    expect(result).toEqual(years)
  })

  it('requests the saved plan file as a blob', async () => {
    const content = new Blob(['plan'], { type: 'application/xml' })
    const adapter: AxiosAdapter = async (config) => {
      seen.push(config)
      return { data: content, status: 200, statusText: 'OK', headers: {}, config }
    }
    apiClient.defaults.adapter = adapter

    const result = await educationalPlanApi.downloadFile('plan-1')

    expect(seen[0]?.url).toBe('/educational-plans/plan-1/file')
    expect(seen[0]?.responseType).toBe('blob')
    expect(result).toBe(content)
  })
})
