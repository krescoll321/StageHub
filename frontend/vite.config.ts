import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // same origin as the page, so the login cookie works without CORS
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
