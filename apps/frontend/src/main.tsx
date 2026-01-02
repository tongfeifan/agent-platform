import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import * as Sentry from '@sentry/react'
import 'antd/dist/reset.css'
import './index.css'
import App from './App.tsx'
import { installCloudbaseAuthFetchBreadcrumbs } from './utils/sentryCloudbaseFetch'

const sentryDsn = import.meta.env.VITE_SENTRY_DSN
if (sentryDsn) {
  const tracesSampleRate = Number(import.meta.env.VITE_SENTRY_TRACES_SAMPLE_RATE ?? '0')
  const environment = import.meta.env.VITE_SENTRY_ENVIRONMENT
  const release = import.meta.env.VITE_SENTRY_RELEASE
  const debug = import.meta.env.VITE_SENTRY_DEBUG === 'true'
  const enableLogs = !['0', 'false', 'no', 'off'].includes(
    String(import.meta.env.VITE_SENTRY_ENABLE_LOGS ?? 'true').trim().toLowerCase(),
  )

  const traceTargets: Array<string | RegExp> = [/^\/api\//]
  const apiBaseUrl = import.meta.env.VITE_API_BASE_URL
  if (apiBaseUrl) traceTargets.push(apiBaseUrl)

  const browserTracing = Sentry.browserTracingIntegration?.()

  Sentry.init({
    dsn: sentryDsn,
    sendDefaultPii: false,
    enableLogs,
    tracesSampleRate,
    environment,
    release,
    debug,
    integrations: browserTracing ? [browserTracing] : undefined,
    tracePropagationTargets: traceTargets,
  })

  installCloudbaseAuthFetchBreadcrumbs()
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000, // 5 分钟
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
)
