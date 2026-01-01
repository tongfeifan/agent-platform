import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  build: {
    // Enable sourcemaps on demand (useful for Sentry symbolication / debugging minified stacks).
    sourcemap: process.env.VITE_SOURCEMAP === 'true',
  },
  server: {
    port: 3000,
    proxy: {
      '/api/management': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/api/runtime': {
        target: 'http://localhost:8001',
        changeOrigin: true,
      },
    },
  },
})
