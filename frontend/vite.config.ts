import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    host: true,
    allowedHosts: [
      '.localhost', 
      '.ngrok.io',
      '.ngrok-free.dev'
    ],
    proxy: {
      '/auth': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/people': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/cameras': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/attendance': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/reports': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/storage': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    }
  }
})
