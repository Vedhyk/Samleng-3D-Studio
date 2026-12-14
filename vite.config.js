import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { studioApiPlugin } from './server/studioApiPlugin.js'

export default defineConfig({
  plugins: [react(), studioApiPlugin()],
  server: { host: '127.0.0.1', port: 5183, strictPort: true, watch: { ignored: ['**/runtime/**', '**/tmp/**', '**/promo-video/export/**', '**/assets/**', '**/.venv/**'] } }
})
