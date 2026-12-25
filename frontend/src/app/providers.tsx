import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { PageErrorListener } from '@/app/page-error-listener'
import { ThemeApplier } from '@/app/theme-applier'
import { SaveStatusIndicator } from '@/shared/ui/save-status'
import { Toaster } from '@/shared/ui/toaster'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false, staleTime: 30_000 },
  },
})

export function AppProviders({ children }: { children: ReactNode }): JSX.Element {
  return (
    <QueryClientProvider client={queryClient}>
      <PageErrorListener />
      <ThemeApplier />
      {children}
      <Toaster richColors closeButton position="top-right" />
      <SaveStatusIndicator />
    </QueryClientProvider>
  )
}
