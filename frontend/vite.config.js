import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// No backend to proxy to any more: routing runs in the browser.
export default defineConfig({
  plugins: [react()],
})
