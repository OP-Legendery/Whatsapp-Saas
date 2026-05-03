import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The backend is mounted at root (e.g. /health, /templates), so we
// strip the `/api` prefix when proxying from the dev server.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
  build: {
    sourcemap: false,
    chunkSizeWarningLimit: 1024,
  },
})
