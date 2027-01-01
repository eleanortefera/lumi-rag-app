import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // While you work on the page, the Python part runs next to it on port 8000.
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})
