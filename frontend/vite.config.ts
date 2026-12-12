import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Bound to loopback only — never exposed to the network (project constraint).
export default defineConfig({
  plugins: [react()],
  server: { host: '127.0.0.1', port: 5190 },
  preview: { host: '127.0.0.1', port: 4173 },
})
