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
})
