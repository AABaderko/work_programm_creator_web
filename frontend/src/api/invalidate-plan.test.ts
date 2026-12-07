import { QueryClient } from '@tanstack/react-query'
import { describe, expect, it, vi } from 'vitest'
import { invalidatePlans } from '@/api/invalidate-plan'
import { queryKeys } from '@/api/query-keys'
describe('invalidatePlans', () => {
  it('инвалидирует список и детальные данные учебных планов', async () => {
    const queryClient = new QueryClient()
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    await invalidatePlans(queryClient)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: queryKeys.educationalPlans })
  })
})
