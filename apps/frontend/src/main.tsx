import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import * as Sentry from '@sentry/react'
import 'antd/dist/reset.css'
import './index.css'
import App from './App.tsx'

Sentry.init({
  dsn: 'https://7ac481043592b895576ff7f2ecd323b8@o4510633783459840.ingest.us.sentry.io/4510633835954176',
  sendDefaultPii: true,
  enableLogs: true,
})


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
