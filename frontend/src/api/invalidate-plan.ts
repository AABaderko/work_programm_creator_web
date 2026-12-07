import type { QueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/api/query-keys'
/** Инвалидирует список и детальные данные плана после изменения его записей. */
export async function invalidatePlans(queryClient: QueryClient): Promise<void> {
  await queryClient.invalidateQueries({ queryKey: queryKeys.educationalPlans })
}
